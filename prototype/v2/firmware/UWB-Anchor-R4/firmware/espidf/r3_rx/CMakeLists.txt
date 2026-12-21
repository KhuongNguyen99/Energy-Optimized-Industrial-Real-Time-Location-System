idf_component_register(SRCS "../../src/r3_rx.c" "r3_ethernet.c"
                       INCLUDE_DIRS "../../include" "."
                       REQUIRES esp_eth esp_netif esp_event driver lwip freertos)
target_compile_features(${COMPONENT_LIB} PUBLIC c_std_11)
