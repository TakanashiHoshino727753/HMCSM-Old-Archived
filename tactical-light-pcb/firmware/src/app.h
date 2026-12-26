#ifndef APP_H
#define APP_H

#include "stm32g0xx_hal.h"

void app_init(void);
void app_task(void);
void app_key_irq(void);

#endif
