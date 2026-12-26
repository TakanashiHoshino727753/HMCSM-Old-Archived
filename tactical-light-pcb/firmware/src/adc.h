#ifndef ADC_H
#define ADC_H

#include "stm32g0xx_hal.h"
#include <stdint.h>

void adc_init(void);
uint16_t adc_read_raw(uint32_t channel);
uint16_t adc_pack_mv(void);
uint16_t adc_cell1_mv(void);
float adc_ntc_celsius(void);

#endif
