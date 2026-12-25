#ifndef ADC_H
#define ADC_H

#include <stdint.h>

void adc_init(void);
uint16_t adc_read_raw(uint32_t channel);
uint16_t adc_cell1_mv(void);
uint16_t adc_pack_mv(void);
uint16_t adc_vbus_mv(void);
uint16_t adc_ntc_mv(void);
int16_t adc_ntc_temp_c(int *fault);

#endif
