cmake_minimum_required(VERSION 3.20)
project(tactical-light-firmware C ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

set(MCU_DEFINES
    STM32G0B1xx
    USE_HAL_DRIVER
    USE_FULL_LL_DRIVER
)

set(INCLUDE_DIRS
    src
    Drivers/STM32G0xx_HAL_Driver/Inc
    Drivers/CMSIS/Device/ST/STM32G0xx/Include
    Drivers/CMSIS/Include
    Middlewares/ST/STM32_USB_Device_Library/Core/Inc
    Middlewares/ST/STM32_USB_Device_Library/Class/CDC/Inc
)

set(HAL_SOURCES
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_cortex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_rcc.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_rcc_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_gpio.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_dma.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_dma_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_pwr.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_pwr_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_flash.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_flash_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_exti.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_i2c.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_i2c_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_adc.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_adc_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_tim.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_tim_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_pcd.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_hal_pcd_ex.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_ll_usb.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_ll_ucpd.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_ll_crs.c
    Drivers/STM32G0xx_HAL_Driver/Src/stm32g0xx_ll_tim.c
)

set(USB_SOURCES
    Middlewares/ST/STM32_USB_Device_Library/Core/Src/usbd_core.c
    Middlewares/ST/STM32_USB_Device_Library/Core/Src/usbd_ctlreq.c
    Middlewares/ST/STM32_USB_Device_Library/Core/Src/usbd_ioreq.c
    Middlewares/ST/STM32_USB_Device_Library/Class/CDC/Src/usbd_cdc.c
)

set(APP_SOURCES
    src/main.c
    src/stm32g0xx_it.c
    src/app.c
    src/adc.c
    src/bq25798.c
    src/pd_sink.c
    src/usbd_conf.c
    src/usbd_desc.c
    src/usbd_cdc_if.c
    Drivers/CMSIS/Device/ST/STM32G0xx/Source/Templates/system_stm32g0xx.c
)

add_executable(tactical-light
    ${APP_SOURCES}
    ${HAL_SOURCES}
    ${USB_SOURCES}
    Drivers/CMSIS/Device/ST/STM32G0xx/Source/Templates/gcc/startup_stm32g0b1xx.s
)

target_include_directories(tactical-light PRIVATE ${INCLUDE_DIRS})
target_compile_definitions(tactical-light PRIVATE ${MCU_DEFINES})

target_compile_options(tactical-light PRIVATE
    -mcpu=cortex-m0plus -mthumb
    -ffunction-sections -fdata-sections -fno-common
    -Wall -Wextra -Wno-unused-parameter
    $<$<CONFIG:Debug>:-O0 -g3>
    $<$<CONFIG:Release>:-Os -g3>
)

target_link_libraries(tactical-light PRIVATE m)

target_link_options(tactical-light PRIVATE
    -mcpu=cortex-m0plus -mthumb
    -T${CMAKE_CURRENT_SOURCE_DIR}/linker/STM32G0B1RBTx_FLASH.ld
    -Wl,--gc-sections
    -Wl,-Map=${CMAKE_CURRENT_BINARY_DIR}/tactical-light.map
    -Wl,--print-memory-usage
    -u _printf_float
    --specs=nosys.specs
)

set_target_properties(tactical-light PROPERTIES
    SUFFIX ".elf"
)

add_custom_command(TARGET tactical-light POST_BUILD
    COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:tactical-light> ${CMAKE_CURRENT_BINARY_DIR}/tactical-light.bin
    COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:tactical-light> ${CMAKE_CURRENT_BINARY_DIR}/tactical-light.hex
    COMMAND ${CMAKE_SIZE} $<TARGET_FILE:tactical-light>
    COMMENT "Creating .bin and .hex"
)
