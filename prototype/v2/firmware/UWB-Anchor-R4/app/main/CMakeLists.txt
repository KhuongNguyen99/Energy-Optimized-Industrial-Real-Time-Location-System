idf_component_register(SRCS "app_main.c" INCLUDE_DIRS "."
                       REQUIRES radio r3_rx esp_timer esp_hw_support lwip)
target_compile_features(${COMPONENT_LIB} PRIVATE c_std_11)
