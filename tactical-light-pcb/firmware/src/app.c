#include "app.h"
#include "board.h"
#include "adc.h"
#include "bq25798.h"
#include "pd_sink.h"
#include "config.h"
#include <string.h>

TIM_HandleTypeDef htim2;
I2C_HandleTypeDef hi2c1;
app_status_t g_st;

static light_mode_t s_light_mode = LIGHT_OFF;
static uint8_t s_laser_on = 0;
static uint32_t s_laser_on_ms = 0;
static uint32_t s_last_adc = 0;
static uint32_t s_last_bq = 0;
static uint32_t s_last_led = 0;
static uint32_t s_btn_press_ms = 0;
static uint32_t s_click_ms = 0;
static uint8_t s_click_count = 0;
static uint8_t s_btn_pressed = 0;
static uint8_t s_btn_stable = 0;
static uint8_t s_btn_deb = 0;
static uint8_t s_long_fired = 0;

static void gpio_init(void)
{
  GPIO_InitTypeDef g = {0};
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();
  __HAL_RCC_GPIOD_CLK_ENABLE();

  /* LED PWM PA0 AF2 (TIM2_CH1) */
  g.Pin = GPIO_PIN_0;
  g.Mode = GPIO_MODE_AF_PP;
  g.Pull = GPIO_NOPULL;
  g.Speed = GPIO_SPEED_FREQ_LOW;
  g.Alternate = GPIO_AF2_TIM2;
  HAL_GPIO_Init(GPIOA, &g);

  /* LEDs PA4..PA7 */
  g.Pin = GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_6 | GPIO_PIN_7;
  g.Mode = GPIO_MODE_OUTPUT_PP;
  g.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOA, &g);
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_6 | GPIO_PIN_7, GPIO_PIN_RESET);

  /* Laser PB4/PB5, charge CE PB10, balance PB11/PB12 */
  g.Pin = GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_10 | GPIO_PIN_11 | GPIO_PIN_12;
  g.Mode = GPIO_MODE_OUTPUT_PP;
  g.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOB, &g);
  HAL_GPIO_WritePin(GPIOB, GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_11 | GPIO_PIN_12, GPIO_PIN_RESET);
  HAL_GPIO_WritePin(GPIOB, GPIO_PIN_10, GPIO_PIN_RESET); /* CE low = charging enabled */

  /* Button/remote inputs */
  g.Pin = GPIO_PIN_0 | GPIO_PIN_1;
  g.Mode = GPIO_MODE_INPUT;
  g.Pull = GPIO_PULLUP;
  HAL_GPIO_Init(GPIOB, &g);

  /* Charge status inputs */
  g.Pin = GPIO_PIN_8 | GPIO_PIN_9;
  g.Mode = GPIO_MODE_INPUT;
  g.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOB, &g);

  /* I2C1 PB6/PB7 AF6 */
  g.Pin = GPIO_PIN_6 | GPIO_PIN_7;
  g.Mode = GPIO_MODE_AF_OD;
  g.Pull = GPIO_NOPULL;
  g.Speed = GPIO_SPEED_FREQ_LOW;
  g.Alternate = GPIO_AF6_I2C1;
  HAL_GPIO_Init(GPIOB, &g);

  /* ADC pins PA1..PA3, PB2 analog */
  g.Pin = GPIO_PIN_1 | GPIO_PIN_2 | GPIO_PIN_3;
  g.Mode = GPIO_MODE_ANALOG;
  g.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOA, &g);
  g.Pin = GPIO_PIN_2;
  g.Mode = GPIO_MODE_ANALOG;
  HAL_GPIO_Init(GPIOB, &g);

  /* UCPD2 CC/DBCC pins PD0..PD3 analog */
  g.Pin = GPIO_PIN_0 | GPIO_PIN_1 | GPIO_PIN_2 | GPIO_PIN_3;
  g.Mode = GPIO_MODE_ANALOG;
  g.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOD, &g);

  /* USB DM/DP PA11/PA12 analog */
  g.Pin = GPIO_PIN_11 | GPIO_PIN_12;
  g.Mode = GPIO_MODE_ANALOG;
  g.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOA, &g);
}

static void tim2_init(void)
{
  __HAL_RCC_TIM2_CLK_ENABLE();
  htim2.Instance = TIM2;
  htim2.Init.Prescaler = 6400 - 1;      /* 64MHz / 6400 = 10kHz */
  htim2.Init.CounterMode = TIM_COUNTERMODE_UP;
  htim2.Init.Period = 1000 - 1;         /* 10Hz default */
  htim2.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
  htim2.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_ENABLE;
  HAL_TIM_PWM_Init(&htim2);

  TIM_OC_InitTypeDef oc = {0};
  oc.OCMode = TIM_OCMODE_PWM1;
  oc.Pulse = 0;
  oc.OCPolarity = TIM_OCPOLARITY_HIGH;
  oc.OCFastMode = TIM_OCFAST_DISABLE;
  HAL_TIM_PWM_ConfigChannel(&htim2, &oc, TIM_CHANNEL_1);
  HAL_TIM_PWM_Start(&htim2, TIM_CHANNEL_1);
  __HAL_TIM_SET_COMPARE(&htim2, TIM_CHANNEL_1, 0);
}

static void i2c_init(void)
{
  __HAL_RCC_I2C1_CLK_ENABLE();
  hi2c1.Instance = I2C1;
  hi2c1.Init.Timing = 0x10707DBC; /* ~100kHz @ 64MHz */
  hi2c1.Init.OwnAddress1 = 0;
  hi2c1.Init.AddressingMode = I2C_ADDRESSINGMODE_7BIT;
  hi2c1.Init.DualAddressMode = I2C_DUALADDRESS_DISABLE;
  hi2c1.Init.OwnAddress2 = 0;
  hi2c1.Init.OwnAddress2Masks = I2C_OA2_NOMASK;
  hi2c1.Init.GeneralCallMode = I2C_GENERALCALL_DISABLE;
  hi2c1.Init.NoStretchMode = I2C_NOSTRETCH_DISABLE;
  HAL_I2C_Init(&hi2c1);
}

void app_init(void)
{
  memset(&g_st, 0, sizeof(g_st));
  gpio_init();
  tim2_init();
  adc_init();
  i2c_init();
  config_load();
  bq_init();
  pd_init();
  s_light_mode = LIGHT_OFF;
  s_laser_on = 0;
  app_set_light(0);
  app_set_laser(0);
}

static void light_apply(void)
{
  light_mode_t m = s_light_mode;
  if (g_st.low_batt || g_st.temp_cutoff || g_st.ntc_fault)
  {
    m = LIGHT_OFF;
  }
  else if (m == LIGHT_ON && g_st.temp_derate)
  {
    m = LIGHT_DERATE;
  }

  uint32_t arr, ccr;
  if (m == LIGHT_OFF)
  {
    arr = 1000 - 1;
    ccr = 0;
  }
  else if (m == LIGHT_ON)
  {
    arr = 1000 - 1;
    ccr = 1000; /* 100% */
  }
  else if (m == LIGHT_STROBE)
  {
    uint32_t hz10 = g_cfg.strobe_hz_x10;
    if (hz10 < 10) hz10 = 10;
    if (hz10 > 500) hz10 = 500;
    /* timer tick = 10kHz; ARR = 100000 / hz10 - 1 */
    arr = (100000UL / hz10) - 1UL;
    if (arr > 65535UL) arr = 65535UL;
    ccr = (arr * g_cfg.strobe_duty_pct) / 100UL;
  }
  else /* LIGHT_DERATE: 200Hz 50% */
  {
    arr = (100000UL / 2000UL) - 1UL; /* 200Hz */
    ccr = arr / 2UL;
  }
  __HAL_TIM_SET_AUTORELOAD(&htim2, arr);
  __HAL_TIM_SET_COMPARE(&htim2, TIM_CHANNEL_1, ccr);
  g_st.light_mode = (uint8_t)m;
}

void app_set_light(int on)
{
  if (!on)
  {
    s_light_mode = LIGHT_OFF;
  }
  else if (s_light_mode == LIGHT_OFF)
  {
    s_light_mode = LIGHT_ON;
  }
  light_apply();
}

void app_set_laser(int on)
{
  s_laser_on = on ? 1 : 0;
  if (s_laser_on)
  {
    s_laser_on_ms = HAL_GetTick();
  }
  HAL_GPIO_WritePin(LASER_PWR_PORT, LASER_PWR_PIN,
                    s_laser_on ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(LASER_EN_PORT, LASER_EN_PIN,
                    (s_laser_on && g_cfg.laser_3wire) ? GPIO_PIN_SET : GPIO_PIN_RESET);
  g_st.laser_on = s_laser_on;
}

void app_toggle_laser(void)
{
  if (g_st.low_batt)
  {
    app_set_laser(0);
    return;
  }
  app_set_laser(!s_laser_on);
}

void app_single_click(void)
{
  if (s_light_mode == LIGHT_OFF)
  {
    s_light_mode = LIGHT_ON;
  }
  else
  {
    s_light_mode = LIGHT_OFF;
  }
  light_apply();
}

void app_double_click(void)
{
  if (s_light_mode == LIGHT_STROBE)
  {
    s_light_mode = LIGHT_ON;
  }
  else
  {
    s_light_mode = LIGHT_STROBE;
  }
  light_apply();
}

void app_long_press(void)
{
  app_toggle_laser();
}

static void button_task(void)
{
  uint32_t now = HAL_GetTick();
  uint8_t raw = (HAL_GPIO_ReadPin(BTN_PORT, BTN_PIN) == GPIO_PIN_RESET) ||
                (HAL_GPIO_ReadPin(REMOTE_PORT, REMOTE_PIN) == GPIO_PIN_RESET);

  if (raw != s_btn_pressed)
  {
    s_btn_pressed = raw;
    s_btn_deb = 0;
  }
  else if (s_btn_deb < 3)
  {
    s_btn_deb++;
  }

  if (s_btn_deb >= 2 && s_btn_stable != s_btn_pressed)
  {
    s_btn_stable = s_btn_pressed;
    if (s_btn_stable)
    {
      s_btn_press_ms = now;
      s_long_fired = 0;
    }
    else if (!s_long_fired)
    {
      uint32_t dur = now - s_btn_press_ms;
      if (dur < 800)
      {
        if (s_click_count == 0)
        {
          s_click_count = 1;
          s_click_ms = now;
        }
        else if ((now - s_click_ms) < 350)
        {
          s_click_count = 0;
          app_double_click();
        }
        else
        {
          s_click_count = 1;
          s_click_ms = now;
        }
      }
    }
  }

  if (s_btn_stable && !s_long_fired && (now - s_btn_press_ms) >= 800)
  {
    s_long_fired = 1;
    app_long_press();
  }
  if (s_click_count == 1 && (now - s_click_ms) >= 350)
  {
    s_click_count = 0;
    app_single_click();
  }
}

static void adc_task(void)
{
  uint32_t now = HAL_GetTick();
  if ((now - s_last_adc) < 100U)
  {
    return;
  }
  s_last_adc = now;

  g_st.pack_mv = adc_pack_mv();
  g_st.cell1_mv = adc_cell1_mv();
  if (g_st.pack_mv > g_st.cell1_mv)
  {
    g_st.cell2_mv = g_st.pack_mv - g_st.cell1_mv;
  }
  else
  {
    g_st.cell2_mv = 0;
  }
  g_st.vbus_mv = adc_vbus_mv();
  int ntc_fault = 0;
  g_st.ntc_c = adc_ntc_temp_c(&ntc_fault);
  g_st.ntc_fault = ntc_fault ? 1 : 0;

  if (g_st.pack_mv < g_cfg.low_batt_mv)
  {
    g_st.low_batt = 1;
  }
  else if (g_st.pack_mv > g_cfg.warn_batt_mv)
  {
    g_st.low_batt = 0;
  }

  if (g_st.ntc_fault || g_st.ntc_c >= g_cfg.cutoff_temp_c)
  {
    g_st.temp_cutoff = 1;
  }
  else if (g_st.ntc_c < (int16_t)g_cfg.cutoff_temp_c - 5)
  {
    g_st.temp_cutoff = 0;
  }
  if (g_st.ntc_c >= g_cfg.derate_temp_c)
  {
    g_st.temp_derate = 1;
  }
  else if (g_st.ntc_c < (int16_t)g_cfg.derate_temp_c - 5)
  {
    g_st.temp_derate = 0;
  }

  if (g_st.low_batt || g_st.temp_cutoff || g_st.ntc_fault)
  {
    if (s_laser_on)
    {
      app_set_laser(0);
    }
  }
  light_apply();
}

static void bq_task(void)
{
  uint32_t now = HAL_GetTick();
  if ((now - s_last_bq) < 500U)
  {
    return;
  }
  s_last_bq = now;

  bq_get_status(&g_st.vbus_present, &g_st.pg, &g_st.chg_stat,
                &g_st.fault0, &g_st.fault1);
  g_st.pd_mv = pd_voltage_mv();
  g_st.pd_ma = pd_current_ma();
  g_st.pd_ready = (uint8_t)pd_ready();

  if (g_st.vbus_present)
  {
    uint16_t ma = (s_light_mode != LIGHT_OFF) ? g_cfg.charge_light_ma
                                              : g_cfg.charge_current_ma;
    bq_set_charge_current_ma(ma);
  }

  /* Laser safety timeout */
  if (s_laser_on && g_cfg.laser_timeout_s != 0 &&
      (now - s_laser_on_ms) > (uint32_t)g_cfg.laser_timeout_s * 1000UL)
  {
    app_set_laser(0);
  }
}

static void balance_task(void)
{
  int charging = g_st.vbus_present && (g_st.chg_stat != 0) && (g_st.chg_stat != 7);
  if (!charging || g_st.low_batt)
  {
    g_st.bal1 = 0;
    g_st.bal2 = 0;
  }
  else
  {
    int32_t diff = (int32_t)g_st.cell1_mv - (int32_t)g_st.cell2_mv;
    if (!g_st.bal1 && diff > 30) g_st.bal1 = 1;
    if (g_st.bal1 && diff < 10) g_st.bal1 = 0;
    if (!g_st.bal2 && diff < -30) g_st.bal2 = 1;
    if (g_st.bal2 && diff > -10) g_st.bal2 = 0;
  }
  HAL_GPIO_WritePin(BAL1_EN_PORT, BAL1_EN_PIN, g_st.bal1 ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(BAL2_EN_PORT, BAL2_EN_PIN, g_st.bal2 ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

static void led_task(void)
{
  uint32_t now = HAL_GetTick();
  if ((now - s_last_led) < 100U)
  {
    return;
  }
  s_last_led = now;

  uint8_t count = 0;
  if (g_st.pack_mv >= 8000) count = 4;
  else if (g_st.pack_mv >= 7600) count = 3;
  else if (g_st.pack_mv >= 7200) count = 2;
  else if (g_st.pack_mv >= 6600) count = 1;

  uint8_t on[4] = {0, 0, 0, 0};
  if (g_st.low_batt)
  {
    on[0] = ((now / 250U) & 1U);
  }
  else if (g_st.vbus_present && g_st.chg_stat != 0 && g_st.chg_stat != 7)
  {
    for (uint8_t i = 0; i < count; i++) on[i] = 1;
    if (count > 0)
    {
      on[count - 1] = ((now / 500U) & 1U);
    }
  }
  else if (g_st.vbus_present && g_st.chg_stat == 7)
  {
    on[0] = on[1] = on[2] = on[3] = 1;
  }
  else
  {
    for (uint8_t i = 0; i < count; i++) on[i] = 1;
  }

  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_4, on[0] ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, on[1] ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_6, on[2] ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_7, on[3] ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

void app_task(void)
{
  pd_task();
  button_task();
  adc_task();
  bq_task();
  balance_task();
  led_task();
}
