#ifndef MAIN_H
#define MAIN_H

#include "stm32g0xx_hal.h"

void Error_Handler(void);
void SystemClock_Config(void);
void MX_GPIO_Init(void);
void MX_I2C1_Init(void);
void MX_TIM2_Init(void);
void MX_USB_Device_Init(void);

#endif
