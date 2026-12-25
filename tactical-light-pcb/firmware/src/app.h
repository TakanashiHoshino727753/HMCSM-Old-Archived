#ifndef APP_H
#define APP_H

#include <stdint.h>

typedef enum
{
  LIGHT_OFF = 0,
  LIGHT_ON,
  LIGHT_STROBE,
  LIGHT_DERATE
} light_mode_t;

typedef struct
{
  uint16_t pack_mv;
  uint16_t cell1_mv;
  uint16_t cell2_mv;
  uint16_t vbus_mv;
  int16_t  ntc_c;
  uint8_t  ntc_fault;
  uint8_t  low_batt;
  uint8_t  temp_derate;
  uint8_t  temp_cutoff;
  uint8_t  vbus_present;
  uint8_t  pg;
  uint8_t  chg_stat;
  uint8_t  fault0;
  uint8_t  fault1;
  uint8_t  light_mode;
  uint8_t  laser_on;
  uint8_t  bal1;
  uint8_t  bal2;
  uint16_t pd_mv;
  uint16_t pd_ma;
  uint8_t  pd_ready;
} app_status_t;

extern app_status_t g_st;

void app_init(void);
void app_task(void);
void app_single_click(void);
void app_double_click(void);
void app_long_press(void);
void app_set_light(int on);
void app_toggle_laser(void);
void app_set_laser(int on);

#endif
