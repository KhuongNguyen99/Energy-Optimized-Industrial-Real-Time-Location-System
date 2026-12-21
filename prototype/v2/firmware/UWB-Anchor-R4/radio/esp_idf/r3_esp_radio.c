#include "r3_esp_radio.h"
#include "deca_interface.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_attr.h"
#include "esp_rom_sys.h"
#include "freertos/task.h"
#include <string.h>

/* R2 electrical map, retained by R3. RST is open drain with no pull-up. */
enum { PIN_SCK=14, PIN_MOSI=13, PIN_MISO=15, PIN_CS=5,
       PIN_IRQ=32, PIN_WAKE=4, PIN_RESET=33, TRANSFER_MAX=1100 };
static spi_device_handle_t slow_device, fast_device, current_device;
static TaskHandle_t owner;
static bool bus_ready, irq_added, owns_isr_service, io_fault, fast_allowed;
static DMA_ATTR uint8_t tx_bytes[TRANSFER_MAX];
static DMA_ATTR uint8_t rx_bytes[TRANSFER_MAX];

bool r3_esp_radio_transport_ok(void) { return !io_fault && current_device != NULL; }

static int transfer(uint16_t header_len, const uint8_t *header,
                    uint16_t body_len, const uint8_t *body,
                    uint8_t *read_buffer, bool append_crc, uint8_t crc)
{
    size_t length = (size_t)header_len + body_len + (append_crc ? 1u : 0u);
    if (!owner || xTaskGetCurrentTaskHandle() != owner || io_fault || !current_device ||
        !header_len || !header || length > TRANSFER_MAX ||
        (body_len && !body && !read_buffer)) { io_fault = true; return DWT_ERROR; }
    memset(tx_bytes, 0, length);
    memset(rx_bytes, 0, length);
    memcpy(tx_bytes, header, header_len);
    if (body_len && body) memcpy(tx_bytes + header_len, body, body_len);
    if (append_crc) tx_bytes[length - 1u] = crc;
    spi_transaction_t transaction = {
        .length = length * 8u, .rxlength = read_buffer ? length * 8u : 0,
        .tx_buffer = tx_bytes, .rx_buffer = read_buffer ? rx_bytes : NULL
    };
    esp_err_t error = spi_device_acquire_bus(current_device, portMAX_DELAY);
    if (error == ESP_OK) {
        gpio_set_level(PIN_CS, 0);
        error = spi_device_polling_transmit(current_device, &transaction);
        gpio_set_level(PIN_CS, 1);
        spi_device_release_bus(current_device);
    }
    if (error != ESP_OK) {
        io_fault = true;
        if (read_buffer) memset(read_buffer, 0, body_len);
        return DWT_ERROR;
    }
    if (read_buffer) memcpy(read_buffer, rx_bytes + header_len, body_len);
    return DWT_SUCCESS;
}

static int read_spi(uint16_t h, uint8_t *header, uint16_t n, uint8_t *out)
{ return transfer(h, header, n, NULL, out, false, 0); }
static int write_spi(uint16_t h, const uint8_t *header, uint16_t n, const uint8_t *body)
{ return transfer(h, header, n, body, NULL, false, 0); }
static int write_crc(uint16_t h, const uint8_t *header, uint16_t n, const uint8_t *body, uint8_t crc)
{ return transfer(h, header, n, body, NULL, true, crc); }
static void slow_rate(void) { current_device = slow_device; }
static void fast_rate(void) { current_device = fast_allowed ? fast_device : slow_device; }
static void wake_device(void)
{
    gpio_set_level(PIN_WAKE, 1);
    esp_rom_delay_us(1000);
    gpio_set_level(PIN_WAKE, 0);
    vTaskDelay(pdMS_TO_TICKS(5) + 1);
}
static struct dwt_spi_s spi_callbacks = {
    .readfromspi=read_spi, .writetospi=write_spi, .writetospiwithcrc=write_crc,
    .setslowrate=slow_rate, .setfastrate=fast_rate
};

/* Hardware ISR does no SPI, queueing or parsing. Driver ISR runs in owner task. */
static void IRAM_ATTR irq_handler(void *argument)
{
    BaseType_t higher = pdFALSE;
    vTaskNotifyGiveFromISR((TaskHandle_t)argument, &higher);
    if (higher) portYIELD_FROM_ISR();
}

void r3_esp_radio_close(r3_qm_t *radio)
{
    if (owner && xTaskGetCurrentTaskHandle() != owner) return;
    if (irq_added) { gpio_isr_handler_remove(PIN_IRQ); irq_added = false; }
    if (radio) r3_qm_stop(radio);
    if (owns_isr_service) { gpio_uninstall_isr_service(); owns_isr_service = false; }
    if (fast_device) { spi_bus_remove_device(fast_device); fast_device = NULL; }
    if (slow_device) { spi_bus_remove_device(slow_device); slow_device = NULL; }
    if (bus_ready) { spi_bus_free(SPI2_HOST); bus_ready = false; }
    current_device = NULL;
    fast_allowed = false;
    owner = NULL;
    gpio_set_level(PIN_CS, 1);
    gpio_set_level(PIN_WAKE, 0);
    /* High on an open drain pin releases it. No high push-pull drive. */
    gpio_set_level(PIN_RESET, 1);
}

esp_err_t r3_esp_radio_open(uint32_t fast_hz, bool scope_verified)
{
    if (owner) return ESP_ERR_INVALID_STATE;
    if (fast_hz < 1000000 || fast_hz > 16000000 ||
        (fast_hz > 1000000 && !scope_verified)) return ESP_ERR_INVALID_ARG;
    owner = xTaskGetCurrentTaskHandle();
    io_fault = false;
    esp_err_t error;
    gpio_config_t cfg = {.pin_bit_mask=(UINT64_C(1)<<PIN_CS)|(UINT64_C(1)<<PIN_WAKE),
        .mode=GPIO_MODE_OUTPUT, .pull_up_en=GPIO_PULLUP_DISABLE,
        .pull_down_en=GPIO_PULLDOWN_DISABLE, .intr_type=GPIO_INTR_DISABLE};
    gpio_set_level(PIN_CS, 1);
    gpio_set_level(PIN_WAKE, 0);
    if ((error=gpio_config(&cfg)) != ESP_OK) goto fail;
    gpio_set_level(PIN_RESET, 1);
    cfg.pin_bit_mask=UINT64_C(1)<<PIN_RESET;
    cfg.mode=GPIO_MODE_OUTPUT_OD;
    if ((error=gpio_config(&cfg)) != ESP_OK) goto fail;
    cfg.pin_bit_mask=UINT64_C(1)<<PIN_IRQ;
    cfg.mode=GPIO_MODE_INPUT;
    cfg.intr_type=GPIO_INTR_POSEDGE;
    if ((error=gpio_config(&cfg)) != ESP_OK) goto fail;
    spi_bus_config_t bus = {.mosi_io_num=PIN_MOSI, .miso_io_num=PIN_MISO,
        .sclk_io_num=PIN_SCK, .quadwp_io_num=-1, .quadhd_io_num=-1,
        .data4_io_num=-1, .data5_io_num=-1, .data6_io_num=-1, .data7_io_num=-1,
        .max_transfer_sz=TRANSFER_MAX};
    if ((error=spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO)) != ESP_OK) goto fail;
    bus_ready = true;
    spi_device_interface_config_t device = {.clock_speed_hz=1000000, .mode=0,
        .spics_io_num=-1, .queue_size=1};
    if ((error=spi_bus_add_device(SPI2_HOST, &device, &slow_device)) != ESP_OK) goto fail;
    device.clock_speed_hz=(int)fast_hz;
    if ((error=spi_bus_add_device(SPI2_HOST, &device, &fast_device)) != ESP_OK) goto fail;
    slow_rate();
    gpio_set_level(PIN_RESET, 0);
    esp_rom_delay_us(2000);
    gpio_set_level(PIN_RESET, 1);
    vTaskDelay(pdMS_TO_TICKS(5) + 1);
    struct dwt_probe_s probe = {.dw=NULL, .spi=&spi_callbacks,
                                .wakeup_device_with_io=wake_device};
    if (dwt_probe(&probe) != DWT_SUCCESS) { error=ESP_FAIL; goto fail; }
    bool idle = false;
    for (unsigned i=0; i<20; ++i) {
        if (dwt_checkidlerc()) { idle=true; break; }
        vTaskDelay(pdMS_TO_TICKS(1) + 1);
    }
    if (!idle || dwt_initialise(DWT_DW_INIT) != DWT_SUCCESS ||
        !r3_esp_radio_transport_ok()) { error=ESP_FAIL; goto fail; }
    fast_allowed = true;
    fast_rate();
    error=gpio_install_isr_service(0);
    if (error == ESP_OK) owns_isr_service=true;
    else if (error != ESP_ERR_INVALID_STATE) goto fail;
    if ((error=gpio_isr_handler_add(PIN_IRQ, irq_handler, owner)) != ESP_OK) goto fail;
    irq_added=true;
    return ESP_OK;
fail:
    r3_esp_radio_close(NULL);
    return error;
}

bool r3_esp_radio_start(r3_qm_t *radio, r3_context_t *output, const r3_qm_options_t *options)
{
    if (!options || !owner || xTaskGetCurrentTaskHandle() != owner) return false;
    r3_qm_options_t effective = *options;
    effective.transport_ok = r3_esp_radio_transport_ok;
    return r3_qm_start(radio, output, &effective);
}

void r3_esp_radio_wait(TickType_t timeout)
{
    if (owner != xTaskGetCurrentTaskHandle()) return;
    /* Level check catches a pending event before registration or after coalescing. */
    if (!gpio_get_level(PIN_IRQ)) ulTaskNotifyTake(pdTRUE, timeout);
}
