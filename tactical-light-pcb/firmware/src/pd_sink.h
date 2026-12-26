#ifndef PD_SINK_H
#define PD_SINK_H

#include "stm32g0xx_hal.h"
#include <stdint.h>
#include <stdbool.h>

typedef enum {
    PD_STATE_DETACHED = 0,
    PD_STATE_ATTACHED,
    PD_STATE_SEND_REQUEST,
    PD_STATE_WAIT_ACCEPT,
    PD_STATE_WAIT_PSRDY,
    PD_STATE_CONTRACT,
    PD_STATE_ERROR
} pd_state_t;

void pd_sink_init(void);
void pd_sink_irq_handler(void);
void pd_sink_task(void);
pd_state_t pd_sink_state(void);
uint16_t pd_sink_voltage_mv(void);
uint16_t pd_sink_current_ma(void);
bool pd_sink_ready(void);

#endif
