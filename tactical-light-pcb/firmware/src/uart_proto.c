#include "uart_proto.h"
#include "app.h"
#include "config.h"
#include "board.h"
#include "stm32g0xx_hal.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

UART_HandleTypeDef huart1;

#define RX_RING 512
static volatile uint8_t s_ring[RX_RING];
static volatile uint16_t s_head = 0;
static volatile uint16_t s_tail = 0;
static char s_line[160];
static uint16_t s_len = 0;
static uint8_t s_rx_byte;

void uart_proto_init(void)
{
  GPIO_InitTypeDef g = {0};
  __HAL_RCC_USART1_CLK_ENABLE();

  g.Pin = GPIO_PIN_9 | GPIO_PIN_10;
  g.Mode = GPIO_MODE_AF_PP;
  g.Pull = GPIO_NOPULL;
  g.Speed = GPIO_SPEED_FREQ_LOW;
  g.Alternate = GPIO_AF1_USART1;
  HAL_GPIO_Init(GPIOA, &g);

  huart1.Instance = USART1;
  huart1.Init.BaudRate = 115200;
  huart1.Init.WordLength = UART_WORDLENGTH_8B;
  huart1.Init.StopBits = UART_STOPBITS_1;
  huart1.Init.Parity = UART_PARITY_NONE;
  huart1.Init.Mode = UART_MODE_TX_RX;
  huart1.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart1.Init.OverSampling = UART_OVERSAMPLING_16;
  huart1.Init.OneBitSampling = UART_ONE_BIT_SAMPLE_DISABLE;
  huart1.Init.ClockPrescaler = UART_PRESCALER_DIV1;
  huart1.AdvancedInit.AdvFeatureInit = UART_ADVFEATURE_NO_INIT;
  HAL_UART_Init(&huart1);

  HAL_NVIC_SetPriority(USART1_IRQn, 1, 0);
  HAL_NVIC_EnableIRQ(USART1_IRQn);
  HAL_UART_Receive_IT(&huart1, &s_rx_byte, 1);
}

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart)
{
  if (huart == &huart1)
  {
    uart_rx_push(s_rx_byte);
    HAL_UART_Receive_IT(&huart1, &s_rx_byte, 1);
  }
}

void uart_rx_push(uint8_t c)
{
  uint16_t next = (uint16_t)((s_head + 1U) % RX_RING);
  if (next != s_tail)
  {
    s_ring[s_head] = c;
    s_head = next;
  }
}

static void reply(const char *s)
{
  HAL_UART_Transmit(&huart1, (uint8_t *)s, (uint16_t)strlen(s), 100);
}

static void reply_status(void)
{
  char b[260];
  snprintf(b, sizeof(b),
           "{\"pack_mv\":%u,\"cell1_mv\":%u,\"cell2_mv\":%u,\"vbus_mv\":%u,"
           "\"ntc_c\":%d,\"ntc_fault\":%u,\"low_batt\":%u,\"temp_derate\":%u,"
           "\"temp_cutoff\":%u,\"vbus\":%u,\"chg_stat\":%u,\"pd_ready\":%u,"
           "\"pd_mv\":%u,\"pd_ma\":%u,\"light\":%u,\"laser\":%u,"
           "\"bal1\":%u,\"bal2\":%u}\r\n",
           g_st.pack_mv, g_st.cell1_mv, g_st.cell2_mv, g_st.vbus_mv,
           g_st.ntc_c, g_st.ntc_fault, g_st.low_batt, g_st.temp_derate,
           g_st.temp_cutoff, g_st.vbus_present, g_st.chg_stat, g_st.pd_ready,
           g_st.pd_mv, g_st.pd_ma, g_st.light_mode, g_st.laser_on,
           g_st.bal1, g_st.bal2);
  reply(b);
}

static void reply_cfg(void)
{
  char b[240];
  snprintf(b, sizeof(b),
           "{\"strobe_hz_x10\":%u,\"strobe_duty\":%u,\"low_batt_mv\":%u,"
           "\"warn_batt_mv\":%u,\"derate_temp_c\":%u,\"cutoff_temp_c\":%u,"
           "\"charge_current_ma\":%u,\"charge_light_ma\":%u,"
           "\"laser_3wire\":%u,\"laser_timeout_s\":%u}\r\n",
           g_cfg.strobe_hz_x10, g_cfg.strobe_duty_pct, g_cfg.low_batt_mv,
           g_cfg.warn_batt_mv, g_cfg.derate_temp_c, g_cfg.cutoff_temp_c,
           g_cfg.charge_current_ma, g_cfg.charge_light_ma,
           g_cfg.laser_3wire, g_cfg.laser_timeout_s);
  reply(b);
}

static int parse_u(const char *s, unsigned *v)
{
  char *end = NULL;
  unsigned long x = strtoul(s, &end, 0);
  if (end == s) return -1;
  *v = (unsigned)x;
  return 0;
}

static void handle_line(char *line)
{
  while (*line == ' ' || *line == '\t') line++;
  if (*line == '\0') return;

  if (!strcmp(line, "STAT?") || !strcmp(line, "status"))
  {
    reply_status();
  }
  else if (!strcmp(line, "CFG?") || !strcmp(line, "config"))
  {
    reply_cfg();
  }
  else if (!strcmp(line, "SAVE"))
  {
    config_save();
    reply("OK SAVED\r\n");
  }
  else if (!strcmp(line, "DEFAULTS"))
  {
    config_defaults();
    reply("OK DEFAULTS (use SAVE)\r\n");
  }
  else if (!strcmp(line, "HELP"))
  {
    reply("CMDS: STAT? CFG? LIGHT 0/1 STROBE 0/1 LASER 0/1 SET <key> <val> SAVE DEFAULTS\r\n"
          "KEYS: STROBE DUTY LOWBATT WARN DERATE CUTOFF CHG CHGLIGHT LASER3W LASERTIMEOUT\r\n");
  }
  else if (!strncmp(line, "LIGHT ", 6))
  {
    unsigned v;
    if (parse_u(line + 6, &v) == 0)
    {
      app_set_light(v ? 1 : 0);
      reply("OK\r\n");
    }
  }
  else if (!strncmp(line, "STROBE ", 7))
  {
    unsigned v;
    if (parse_u(line + 7, &v) == 0)
    {
      int want = v ? 1 : 0;
      int is_strobe = (g_st.light_mode == 2);
      if (want != is_strobe) app_double_click();
      reply("OK\r\n");
    }
  }
  else if (!strncmp(line, "LASER ", 6))
  {
    unsigned v;
    if (parse_u(line + 6, &v) == 0)
    {
      app_set_laser(v ? 1 : 0);
      reply("OK\r\n");
    }
  }
  else if (!strncmp(line, "SET ", 4))
  {
    char *key = line + 4;
    char *sp = strchr(key, ' ');
    if (!sp) { reply("ERR ARGS\r\n"); return; }
    *sp = '\0';
    unsigned v;
    if (parse_u(sp + 1, &v) != 0) { reply("ERR VALUE\r\n"); return; }
    if (!strcmp(key, "STROBE")) g_cfg.strobe_hz_x10 = (uint16_t)v;
    else if (!strcmp(key, "DUTY")) g_cfg.strobe_duty_pct = (uint8_t)v;
    else if (!strcmp(key, "LOWBATT")) g_cfg.low_batt_mv = (uint16_t)v;
    else if (!strcmp(key, "WARN")) g_cfg.warn_batt_mv = (uint16_t)v;
    else if (!strcmp(key, "DERATE")) g_cfg.derate_temp_c = (uint8_t)v;
    else if (!strcmp(key, "CUTOFF")) g_cfg.cutoff_temp_c = (uint8_t)v;
    else if (!strcmp(key, "CHG")) g_cfg.charge_current_ma = (uint16_t)v;
    else if (!strcmp(key, "CHGLIGHT")) g_cfg.charge_light_ma = (uint16_t)v;
    else if (!strcmp(key, "LASER3W")) g_cfg.laser_3wire = (uint8_t)v;
    else if (!strcmp(key, "LASERTIMEOUT")) g_cfg.laser_timeout_s = (uint16_t)v;
    else { reply("ERR KEY\r\n"); return; }
    reply("OK\r\n");
  }
  else
  {
    reply("ERR CMD\r\n");
  }
}

void uart_proto_task(void)
{
  while (s_tail != s_head)
  {
    char c = (char)s_ring[s_tail];
    s_tail = (uint16_t)((s_tail + 1U) % RX_RING);
    if (c == '\r') continue;
    if (c == '\n')
    {
      s_line[s_len] = '\0';
      handle_line(s_line);
      s_len = 0;
    }
    else if (s_len < sizeof(s_line) - 1)
    {
      s_line[s_len++] = c;
    }
    else
    {
      s_len = 0;
    }
  }
}
