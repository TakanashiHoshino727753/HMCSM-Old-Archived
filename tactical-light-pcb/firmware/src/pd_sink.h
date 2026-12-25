#ifndef PD_SINK_H
#define PD_SINK_H

#include <stdint.h>

void pd_init(void);
void pd_task(void);
void pd_irq_handler(void);
int pd_attached(void);
int pd_ready(void);
uint16_t pd_voltage_mv(void);
uint16_t pd_current_ma(void);

#endif
