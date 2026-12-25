cmake_minimum_required(VERSION 3.20)
project(tactical_light_fw C ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

set(MCU_FLAGS "-mcpu=cortex-m0plus -mthumb -mfloat-abi=soft")

set(CMAKE_C_FLAGS "${MCU_FLAGS} -Os -g -Wall -Wextra -Wno-unused-parameter -ffunction-sections -fdata-sections -fno-common")
set(CMAKE_ASM_FLAGS "${MCU_FLAGS} -g")
set(CMAKE_EXE_LINKER_FLAGS "${MCU_FLAGS} -Wl,--gc-sections -specs=nano.specs -specs=nosys.specs -Wl,-Map=tactical_light.map")

set(DRV Drivers/trimmed)
set(HAL ${DRV}/STM32G0xx_HAL_Driver)
set(CMSIS ${DRV}/CMSIS)
set(USBD ${DRV}/STM32_USB_Device_Library)

include_directories(
  src
  ${CMSIS}/Include
  ${CMSIS}/Device/ST/STM32G0xx/Include
  ${HAL}/Inc
)

set(SOURCES
  src/main.c
  src/app.c
  src/adc.c
  src/bq25798.c
  src/pd_sink.c
  src/config.c
  src/uart_proto.c
  src/stm32g0xx_it.c
  ${CMSIS}/Device/ST/STM32G0xx/Source/Templates/system_stm32g0xx.c
  ${CMSIS}/Device/ST/STM32G0xx/Source/Templates/gcc/startup_stm32g071xx.s
  ${HAL}/Src/stm32g0xx_hal.c
  ${HAL}/Src/stm32g0xx_hal_cortex.c
  ${HAL}/Src/stm32g0xx_hal_rcc.c
  ${HAL}/Src/stm32g0xx_hal_rcc_ex.c
  ${HAL}/Src/stm32g0xx_hal_gpio.c
  ${HAL}/Src/stm32g0xx_hal_dma.c
  ${HAL}/Src/stm32g0xx_hal_dma_ex.c
  ${HAL}/Src/stm32g0xx_hal_pwr.c
  ${HAL}/Src/stm32g0xx_hal_pwr_ex.c
  ${HAL}/Src/stm32g0xx_hal_flash.c
  ${HAL}/Src/stm32g0xx_hal_flash_ex.c
  ${HAL}/Src/stm32g0xx_hal_i2c.c
  ${HAL}/Src/stm32g0xx_hal_i2c_ex.c
  ${HAL}/Src/stm32g0xx_hal_adc.c
  ${HAL}/Src/stm32g0xx_hal_adc_ex.c
  ${HAL}/Src/stm32g0xx_hal_tim.c
  ${HAL}/Src/stm32g0xx_hal_tim_ex.c
  ${HAL}/Src/stm32g0xx_hal_uart.c
  ${HAL}/Src/stm32g0xx_hal_uart_ex.c
  ${HAL}/Src/stm32g0xx_ll_ucpd.c
)

add_executable(tactical_light_fw ${SOURCES})
target_compile_definitions(tactical_light_fw PRIVATE
  STM32G071xx
  USE_HAL_DRIVER
  USE_FULL_LL_DRIVER
)

target_link_libraries(tactical_light_fw PRIVATE m)
target_link_options(tactical_light_fw PRIVATE
  -T${CMAKE_SOURCE_DIR}/linker/STM32G071RBTx_FLASH.ld
)

add_custom_command(TARGET tactical_light_fw POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy $<TARGET_FILE:tactical_light_fw> tactical_light_fw.elf
  COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:tactical_light_fw> tactical_light_fw.bin
  COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:tactical_light_fw> tactical_light_fw.hex
  COMMAND ${CMAKE_SIZE} $<TARGET_FILE:tactical_light_fw>
  COMMENT "Generate .elf/.bin/.hex and print size"
)
