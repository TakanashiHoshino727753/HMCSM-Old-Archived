#include "config.h"
#include "stm32g0xx_hal.h"
#include <string.h>

#define CFG_ADDR 0x0801F800UL /* last 2KB page of 128KB flash */

app_config_t g_cfg;

static uint32_t cfg_checksum(const app_config_t *c)
{
  const uint8_t *p = (const uint8_t *)c;
  uint32_t sum = 0x12345678UL;
  for (uint32_t i = 0; i < sizeof(app_config_t) - sizeof(uint32_t); i++)
  {
    sum = (sum << 5) ^ (sum >> 3) ^ p[i];
  }
  return sum;
}

void config_defaults(void)
{
  memset(&g_cfg, 0, sizeof(g_cfg));
  g_cfg.magic = CFG_MAGIC;
  g_cfg.strobe_hz_x10 = 100;
  g_cfg.strobe_duty_pct = 50;
  g_cfg.low_batt_mv = 6000;
  g_cfg.warn_batt_mv = 6600;
  g_cfg.derate_temp_c = 75;
  g_cfg.cutoff_temp_c = 90;
  g_cfg.charge_current_ma = 2000;
  g_cfg.charge_light_ma = 500;
  g_cfg.laser_3wire = 0;
  g_cfg.laser_timeout_s = 300;
  g_cfg.crc = cfg_checksum(&g_cfg);
}

void config_load(void)
{
  const app_config_t *p = (const app_config_t *)CFG_ADDR;
  if (p->magic == CFG_MAGIC && p->crc == cfg_checksum(p) &&
      p->strobe_hz_x10 >= 10 && p->strobe_hz_x10 <= 500 &&
      p->strobe_duty_pct >= 5 && p->strobe_duty_pct <= 95 &&
      p->cutoff_temp_c > p->derate_temp_c &&
      p->charge_current_ma >= 100 && p->charge_current_ma <= 3000)
  {
    memcpy(&g_cfg, p, sizeof(g_cfg));
  }
  else
  {
    config_defaults();
  }
}

void config_save(void)
{
  FLASH_EraseInitTypeDef er = {0};
  uint32_t page_err = 0;
  uint64_t buf[sizeof(app_config_t) / 8 + 1];
  g_cfg.magic = CFG_MAGIC;
  g_cfg.crc = cfg_checksum(&g_cfg);
  memset(buf, 0xFF, sizeof(buf));
  memcpy(buf, &g_cfg, sizeof(g_cfg));

  HAL_FLASH_Unlock();
  er.TypeErase = FLASH_TYPEERASE_PAGES;
  er.Banks = FLASH_BANK_1;
  er.Page = 63;
  er.NbPages = 1;
  if (HAL_FLASHEx_Erase(&er, &page_err) == HAL_OK)
  {
    for (uint32_t i = 0; i < sizeof(buf) / 8; i++)
    {
      HAL_FLASH_Program(FLASH_TYPEPROGRAM_DOUBLEWORD, CFG_ADDR + i * 8, buf[i]);
    }
  }
  HAL_FLASH_Lock();
}
