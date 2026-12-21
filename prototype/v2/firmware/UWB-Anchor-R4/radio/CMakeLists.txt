# Supply licensed Qorvo sources and platform support as an external component.
if(NOT R3_QORVO_COMPONENT)
    set(R3_QORVO_COMPONENT "$ENV{R3_QORVO_COMPONENT}")
endif()
if(NOT R3_QORVO_COMPONENT)
    message(FATAL_ERROR "Set R3_QORVO_COMPONENT to your licensed QM33120W driver component")
endif()
idf_component_register(
    SRCS "src/r3_qm33120.c" "src/r3_u3.c" "esp_idf/r3_esp_radio.c"
    INCLUDE_DIRS "include"
    REQUIRES driver freertos r3_rx ${R3_QORVO_COMPONENT}
)
