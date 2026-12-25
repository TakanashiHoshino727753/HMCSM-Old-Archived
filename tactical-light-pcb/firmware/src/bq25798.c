#include "bq25798.h"
#include "stm32g0xx_hal.h"

extern I2C_HandleTypeDef hi2c1;

int bq_write_reg(uint8_t reg, uint8_t val)
{
  return (HAL_I2C_Mem_Write(&hi2c1, BQ_I2C_ADDR, reg, I2C_MEMADD_SIZE_8BIT,
                            &val, 1, 50) == HAL_OK) ? 0 : -1;
}

int bq_read_reg(uint8_t reg, uint8_t *val)
{
  return (HAL_I2C_Mem_Read(&hi2c1, BQ_I2C_ADDR, reg, I2C_MEMADD_SIZE_8BIT,
                           val, 1, 50) == HAL_OK) ? 0 : -1;
}

int bq_write16(uint8_t reg, uint16_t val)
{
  uint8_t b[2] = { (uint8_t)(val >> 8), (uint8_t)(val & 0xFF) };
  return (HAL_I2C_Mem_Write(&hi2c1, BQ_I2C_ADDR, reg, I2C_MEMADD_SIZE_8BIT,
                            b, 2, 50) == HAL_OK) ? 0 : -1;
}

int bq_read16(uint8_t reg, uint16_t *val)
{
  uint8_t b[2];
  if (HAL_I2C_Mem_Read(&hi2c1, BQ_I2C_ADDR, reg, I2C_MEMADD_SIZE_8BIT,
                       b, 2, 50) != HAL_OK)
  {
    return -1;
  }
  *val = ((uint16_t)b[0] << 8) | b[1];
  return 0;
}

int bq_set_charge_current_ma(uint16_t ma)
{
  if (ma > 5000) ma = 5000;
  return bq_write16(0x03, (uint16_t)(ma / 10));
}

int bq_set_input_current_ma(uint16_t ma)
{
  if (ma < 100) ma = 100;
  if (ma > 3300) ma = 3300;
  return bq_write16(0x06, (uint16_t)(ma / 10));
}

int bq_init(void)
{
  uint8_t v;

  /* VAC_OVP = 12V, watchdog disabled (REG10 = 0xA0) */
  if (bq_write_reg(0x10, 0xA0)) return -1;

  /* VSYSMIN = 6.0V: (6000-2500)/250 = 14 */
  if (bq_write_reg(0x00, 0x0E)) return -1;

  /* VREG = 8.4V (840 x 10mV) */
  if (bq_write16(0x01, 840)) return -1;

  /* Input current limit 2A */
  if (bq_set_input_current_ma(2000)) return -1;

  /* VINDPM = 4.6V (46 x 100mV) so 5V fallback can still charge */
  if (bq_write_reg(0x05, 46)) return -1;

  /* CELL = 2S, keep other bits */
  if (bq_read_reg(0x0A, &v)) return -1;
  if (bq_write_reg(0x0A, (uint8_t)((v & 0x3F) | 0x40))) return -1;

  /* Charge current 2A default */
  if (bq_set_charge_current_ma(2000)) return -1;

  /* Enable charging (EN_CHG = 1), keep other bits */
  if (bq_read_reg(0x0F, &v)) return -1;
  if (bq_write_reg(0x0F, (uint8_t)(v | 0x20))) return -1;

  /* Disable ship FET driver unused pin cap is external; nothing else */
  return 0;
}

void bq_get_status(uint8_t *vbus_present, uint8_t *pg, uint8_t *chg_stat,
                   uint8_t *fault0, uint8_t *fault1)
{
  uint8_t s0 = 0, s1 = 0, f0 = 0, f1 = 0;
  bq_read_reg(0x1B, &s0);
  bq_read_reg(0x1C, &s1);
  bq_read_reg(0x20, &f0);
  bq_read_reg(0x21, &f1);
  if (vbus_present) *vbus_present = s0 & 0x01;
  if (pg) *pg = (s0 >> 3) & 0x01;
  if (chg_stat) *chg_stat = (s1 >> 5) & 0x07;
  if (fault0) *fault0 = f0;
  if (fault1) *fault1 = f1;
}
