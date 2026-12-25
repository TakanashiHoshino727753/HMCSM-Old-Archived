#ifndef CONFIG_H
#define CONFIG_H

#include <stdint.h>

#define CFG_MAGIC 0x544C4331UL /* "TLC1" */

typedef struct
{
  uint32_t magic;
  uint16_t strobe_hz_x10;      /* 100 = 10.0 Hz */
  uint8_t  strobe_duty_pct;    /* 50 */
  uint16_t low_batt_mv;        /* 6000 */
  uint16_t warn_batt_mv;       /* 6600 */
  uint8_t  derate_temp_c;      /* 75 */
  uint8_t  cutoff_temp_c;      /* 90 */
  uint16_t charge_current_ma;  /* 2000 when light off */
  uint16_t charge_light_ma;    /* 500 when light on */
  uint8_t  laser_3wire;        /* 1 = drive EN pin, 0 = 2-wire module */
  uint16_t laser_timeout_s;    /* 300, 0 = disabled */
  uint8_t  reserved[3];
  uint32_t crc;                /* simple XOR/sum checksum */
} app_config_t;

extern app_config_t g_cfg;

void config_load(void);
void config_save(void);
void config_defaults(void);

#endif
