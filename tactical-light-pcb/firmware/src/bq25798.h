#ifndef BQ25798_H
#define BQ25798_H

#include "stm32g0xx_hal.h"
#include <stdint.h>
#include <stdbool.h>

#define BQ25798_ADDR8 0xD6U

typedef struct {
    bool present;
    bool charging;
    bool input_present;
    uint16_t vbus_mv;
    uint16_t ibus_ma;
    uint16_t vbat_mv;
    uint16_t ibat_ma;
    uint8_t status;
    uint8_t fault;
} bq25798_state_t;

void bq25798_init(I2C_HandleTypeDef *hi2c);
bool bq25798_write_reg(uint8_t reg, uint8_t val);
bool bq25798_read_reg(uint8_t reg, uint8_t *val);
bool bq25798_update_reg(uint8_t reg, uint8_t mask, uint8_t val);
void bq25798_set_charge_current(uint16_t ma);
void bq25798_set_input_current(uint16_t ma);
void bq25798_set_charge_voltage(uint16_t mv);
void bq25798_enable_charge(bool en);
void bq25798_set_vbus_ovp_12v(void);
void bq25798_read_state(bq25798_state_t *st);
void bq25798_poll(bq25798_state_t *st);

#endif
