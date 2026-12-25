#ifndef BQ25798_H
#define BQ25798_H

#include <stdint.h>

#define BQ_I2C_ADDR 0xD6 /* 0x6B << 1 */

int bq_init(void);
int bq_write_reg(uint8_t reg, uint8_t val);
int bq_read_reg(uint8_t reg, uint8_t *val);
int bq_write16(uint8_t reg, uint16_t val);
int bq_read16(uint8_t reg, uint16_t *val);
int bq_set_charge_current_ma(uint16_t ma);
int bq_set_input_current_ma(uint16_t ma);
void bq_get_status(uint8_t *vbus_present, uint8_t *pg, uint8_t *chg_stat,
                   uint8_t *fault0, uint8_t *fault1);

#endif
