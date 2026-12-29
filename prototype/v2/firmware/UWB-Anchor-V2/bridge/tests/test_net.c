#include "../w6300_net.h"
#include "mock/ethchip_conf.h"
#include <assert.h>
#include <stdio.h>
unsigned mock_id, mock_cr, mock_sr, mock_ir, mock_link, mock_space, mock_sends;
uint8_t mock_mac[6], mock_ip[4];
static uint8_t packet[1312] = {'A','V','2','D',101,0,40,1};

static void ready(uint32_t start) {
    mock_id = 0x6300; mock_link = 1; mock_space = 4096;
    mock_cr = mock_ir = mock_sr = 0;
    net_init(start);
    assert(!net_submit(packet, sizeof(packet), start));
    assert(net_poll(start + 99999) == 0);
    assert(net_poll(start + 100000) == 0);
    assert(net_poll(start + 200000) == 0);
    assert(mock_cr == Sn_CR_OPEN);
    mock_cr = 0; mock_sr = SOCK_UDP;
    assert(net_poll(start + 200001) == 0);
}

int main(void) {
    ready(0);
    assert(net_submit(packet, sizeof(packet), 201000));
    assert(net_busy());
    assert(!net_submit(packet, sizeof(packet), 201001));
    assert(net_poll(250000) == 0 && net_busy());
    mock_cr = 0; mock_ir = Sn_IR_SENDOK;
    assert(net_poll(250001) == 0 && !net_busy());
    assert(net_submit(packet, sizeof(packet), 251000));
    assert(net_poll(350999) == 0);
    assert(net_poll(351000) == 40); /* Stuck command / ARP times out once. */
    assert(net_poll(351001) == 0 && !net_busy());
    ready(1000000);
    assert(net_submit(packet, sizeof(packet), 1201000));
    mock_ir = Sn_IR_TIMEOUT;
    assert(net_poll(1201001) == 40);
    assert(net_poll(1201002) == 0);
    ready(2000000);
    mock_link = 0;
    assert(!net_submit(packet, sizeof(packet), 2201000));
    mock_link = 1;
    assert(net_submit(packet, sizeof(packet), 2201001));
    mock_link = 0;
    assert(net_poll(2201002) == 40);
    ready(UINT32_MAX - 300000);
    assert(net_submit(packet, sizeof(packet), UINT32_MAX - 50000));
    assert(net_poll(49998) == 0);
    assert(net_poll(49999) == 40);
    ready(3000000);
    mock_space = 0;
    assert(!net_submit(packet, sizeof(packet), 3201000));
    /* Missing controller must remain responsive and retry, never spin. */
    mock_id = 0; net_init(4000000);
    for (uint32_t t = 4000000; t < 7000000; t += 1000) {
        assert(net_poll(t) == 0);
        assert(!net_submit(packet, sizeof(packet), t));
    }
    puts("PASS network success, missing controller, link outage, SEND timeout, recovery, timer wrap");
}
