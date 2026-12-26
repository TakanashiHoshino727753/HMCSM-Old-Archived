#include "bq25798.h"

static I2C_HandleTypeDef *bq_i2c;

static bool write_reg_raw(uint8_t reg, uint8_t val)
{
    if (!bq_i2c) return false;
    return HAL_I2C_Mem_Write(bq_i2c, BQ25798_ADDR8, reg, I2C_MEMADD_SIZE_8BIT,
                             &val, 1, 50) == HAL_OK;
}

static bool read_reg_raw(uint8_t reg, uint8_t *val)
{
    if (!bq_i2c) return false;
    return HAL_I2C_Mem_Read(bq_i2c, BQ25798_ADDR8, reg, I2C_MEMADD_SIZE_8BIT,
                            val, 1, 50) == HAL_OK;
}

bool bq25798_write_reg(uint8_t reg, uint8_t val) { return write_reg_raw(reg, val); }
bool bq25798_read_reg(uint8_t reg, uint8_t *val) { return read_reg_raw(reg, val); }

bool bq25798_update_reg(uint8_t reg, uint8_t mask, uint8_t val)
{
    uint8_t cur;
    if (!read_reg_raw(reg, &cur)) return false;
    cur = (uint8_t)((cur & ~mask) | (val & mask));
    return write_reg_raw(reg, cur);
}

void bq25798_init(I2C_HandleTypeDef *hi2c)
{
    bq_i2c = hi2c;
    write_reg_raw(0x10, 0xA0);
    write_reg_raw(0x0A, 0x63);
    write_reg_raw(0x00, 0x0E);
    write_reg_raw(0x01, 0x48);
    write_reg_raw(0x02, 0x03);
    write_reg_raw(0x03, 0xC8);
    write_reg_raw(0x04, 0x00);
    write_reg_raw(0x05, 0x2E);
    write_reg_raw(0x06, 0xC8);
    write_reg_raw(0x07, 0x00);
    write_reg_raw(0x0F, 0xA2);
}

void bq25798_set_charge_current(uint16_t ma)
{
    uint16_t code = ma / 10U;
    if (code > 5000U) code = 5000U;
    write_reg_raw(0x03, (uint8_t)(code & 0xFFU));
    write_reg_raw(0x04, (uint8_t)((code >> 8) & 0xFFU));
}

void bq25798_set_input_current(uint16_t ma)
{
    uint16_t code = ma / 10U;
    if (code > 5000U) code = 5000U;
    write_reg_raw(0x06, (uint8_t)(code & 0xFFU));
    write_reg_raw(0x07, (uint8_t)((code >> 8) & 0xFFU));
}

void bq25798_set_charge_voltage(uint16_t mv)
{
    uint16_t code = mv / 10U;
    write_reg_raw(0x01, (uint8_t)(code & 0xFFU));
    write_reg_raw(0x02, (uint8_t)((code >> 8) & 0xFFU));
}

void bq25798_enable_charge(bool en)
{
    bq25798_update_reg(0x0F, 0x20, en ? 0x20 : 0x00);
}

void bq25798_set_vbus_ovp_12v(void) { write_reg_raw(0x10, 0xA0); }

void bq25798_read_state(bq25798_state_t *st)
{
    uint8_t s0 = 0, s1 = 0, f0 = 0, f1 = 0;
    uint8_t ibus_l = 0, ibus_h = 0, ibat_l = 0, ibat_h = 0;
    uint8_t vbus_l = 0, vbus_h = 0, vbat_l = 0, vbat_h = 0;
    if (!st) return;
    st->present = read_reg_raw(0x1B, &s0);
    read_reg_raw(0x1C, &s1);
    read_reg_raw(0x20, &f0);
    read_reg_raw(0x21, &f1);
    read_reg_raw(0x31, &ibus_l);
    read_reg_raw(0x32, &ibus_h);
    read_reg_raw(0x33, &ibat_l);
    read_reg_raw(0x34, &ibat_h);
    read_reg_raw(0x35, &vbus_l);
    read_reg_raw(0x36, &vbus_h);
    read_reg_raw(0x3B, &vbat_l);
    read_reg_raw(0x3C, &vbat_h);
    st->status = s0;
    st->fault = f0;
    st->input_present = (s0 & 0x01U) != 0U;
    st->charging = ((s1 >> 5) & 0x07U) >= 1U && ((s1 >> 5) & 0x07U) <= 6U;
    st->vbus_mv = (uint16_t)((vbus_h << 8) | vbus_l);
    st->ibus_ma = (uint16_t)((ibus_h << 8) | ibus_l);
    st->vbat_mv = (uint16_t)((vbat_h << 8) | vbat_l);
    st->ibat_ma = (uint16_t)((ibat_h << 8) | ibat_l);
    (void)f1;
}

void bq25798_poll(bq25798_state_t *st) { bq25798_read_state(st); }
