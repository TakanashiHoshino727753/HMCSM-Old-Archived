#include "app.h"
#include "board.h"
#include "adc.h"
#include "bq25798.h"
#include "pd_sink.h"
#include "usbd_cdc_if.h"
#include "usbd_core.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

extern I2C_HandleTypeDef hi2c1;
extern TIM_HandleTypeDef htim2;
extern USBD_HandleTypeDef hUsbDeviceFS;

typedef enum {
    LED_MODE_OFF = 0,
    LED_MODE_ON,
    LED_MODE_STROBE,
    LED_MODE_MANUAL
} led_mode_t;

static led_mode_t led_mode = LED_MODE_OFF;
static uint8_t led_manual_duty = 0U;
static uint8_t laser_on = 0U;
static uint8_t strobe_phase = 0U;
static uint32_t last_strobe_ms = 0U;
static uint32_t last_sense_ms = 0U;
static uint32_t last_charger_ms = 0U;
static uint32_t last_pd_ms = 0U;
static uint32_t last_status_ms = 0U;

static uint16_t pack_mv = 0U;
static uint16_t cell1_mv = 0U;
static uint16_t cell2_mv = 0U;
static float ntc_c = 25.0f;
static bq25798_state_t chg;
static uint8_t tcpp_fault = 0U;

static uint8_t bal_active = 0U;
static uint8_t bal_cell = 0U;
static int8_t bal_override = -1; /* -1 auto, 0 off, 1 cell1, 2 cell2 */

/* Key debounce / click state */
static uint8_t key_raw = 0U;
static uint8_t key_stable = 0U;
static uint32_t key_change_ms = 0U;
static uint32_t key_down_ms = 0U;
static uint32_t key_release_ms = 0U;
static uint8_t click_count = 0U;
static uint8_t long_fired = 0U;

/* USB command line buffer */
static char cmd_buf[96];
static uint8_t cmd_len = 0U;

static void led_set_duty(uint8_t percent)
{
    if (percent > 100U) percent = 100U;
    uint32_t ccr = ((uint32_t)percent * 1000U) / 100U;
    if (percent >= 100U) ccr = 1000U;
    __HAL_TIM_SET_COMPARE(&htim2, LED_PWM_TIM_CH, ccr);
}

static uint8_t ntc_derate_percent(void)
{
    if (ntc_c >= NTC_SHUTDOWN_C) return 0U;
    if (ntc_c <= NTC_DERATE_C) return 100U;
    float span = NTC_SHUTDOWN_C - NTC_DERATE_C;
    float pct = (NTC_SHUTDOWN_C - ntc_c) * 100.0f / span;
    if (pct < 0.0f) pct = 0.0f;
    if (pct > 100.0f) pct = 100.0f;
    return (uint8_t)pct;
}

static void laser_set(uint8_t on)
{
    laser_on = on ? 1U : 0U;
    HAL_GPIO_WritePin(LASER_EN_PORT, LASER_EN_PIN, laser_on ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

static void led_apply(void)
{
    uint8_t derate = ntc_derate_percent();
    if (pack_mv > 0U && pack_mv < PACK_CUTOFF_MV) {
        derate = 0U;
    }
    uint8_t duty = 0U;
    switch (led_mode) {
    case LED_MODE_ON:
        duty = derate;
        break;
    case LED_MODE_STROBE:
        duty = strobe_phase ? derate : 0U;
        break;
    case LED_MODE_MANUAL:
        duty = (uint8_t)(((uint16_t)led_manual_duty * derate) / 100U);
        break;
    default:
        duty = 0U;
        break;
    }
    led_set_duty(duty);
}

static void status_leds_update(void)
{
    GPIO_PinState r = GPIO_PIN_RESET, y = GPIO_PIN_RESET, g1 = GPIO_PIN_RESET, g2 = GPIO_PIN_RESET;
    if (pack_mv < PACK_WARN_MV) {
        r = GPIO_PIN_SET;
    } else if (pack_mv < 7200U) {
        y = GPIO_PIN_SET;
    } else if (pack_mv < 7800U) {
        g1 = GPIO_PIN_SET;
    } else {
        g2 = GPIO_PIN_SET;
    }
    HAL_GPIO_WritePin(LED_RED_PORT, LED_RED_PIN, r);
    HAL_GPIO_WritePin(LED_YEL_PORT, LED_YEL_PIN, y);
    HAL_GPIO_WritePin(LED_GRN1_PORT, LED_GRN1_PIN, g1);
    HAL_GPIO_WritePin(LED_GRN2_PORT, LED_GRN2_PIN, g2);
}

static void balancing_update(void)
{
    if (bal_override == 0) {
        bal_active = 0U;
    } else if (bal_override == 1) {
        bal_active = 1U; bal_cell = 1U;
    } else if (bal_override == 2) {
        bal_active = 1U; bal_cell = 2U;
    } else {
        int32_t diff = (int32_t)cell1_mv - (int32_t)cell2_mv;
        int32_t adiff = diff < 0 ? -diff : diff;
        if (!bal_active && adiff > (int32_t)BAL_START_MV && pack_mv > PACK_CUTOFF_MV) {
            bal_active = 1U;
            bal_cell = (diff > 0) ? 1U : 2U;
        } else if (bal_active && adiff < (int32_t)BAL_STOP_MV) {
            bal_active = 0U;
        } else if (bal_active) {
            if (diff > 5) bal_cell = 1U;
            else if (diff < -5) bal_cell = 2U;
        }
    }
    HAL_GPIO_WritePin(BAL1_EN_PORT, BAL1_EN_PIN,
                      (bal_active && bal_cell == 1U) ? GPIO_PIN_SET : GPIO_PIN_RESET);
    HAL_GPIO_WritePin(BAL2_EN_PORT, BAL2_EN_PIN,
                      (bal_active && bal_cell == 2U) ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

static void sense_update(void)
{
    pack_mv = adc_pack_mv();
    cell1_mv = adc_cell1_mv();
    cell2_mv = (pack_mv > cell1_mv) ? (uint16_t)(pack_mv - cell1_mv) : 0U;
    ntc_c = adc_ntc_celsius();
    status_leds_update();
    balancing_update();
}

static void charger_update(void)
{
    bq25798_poll(&chg);
    bool input = chg.present && chg.input_present;
    if (input && pack_mv < 8300U) {
        HAL_GPIO_WritePin(CHG_CE_PORT, CHG_CE_PIN, GPIO_PIN_RESET);
        bq25798_enable_charge(true);
    } else {
        HAL_GPIO_WritePin(CHG_CE_PORT, CHG_CE_PIN, GPIO_PIN_SET);
        bq25798_enable_charge(false);
    }
}

static void pd_update(void)
{
    pd_sink_task();
    uint16_t ma = pd_sink_ready() ? pd_sink_current_ma() : 1500U;
    if (ma < 500U) ma = 500U;
    bq25798_set_input_current(ma);
}

static void send_text(const char *s)
{
    CDC_Transmit_FS((uint8_t *)s, (uint16_t)strlen(s));
}

static void send_status(void)
{
    char buf[192];
    snprintf(buf, sizeof(buf),
             "BAT=%umV C1=%umV C2=%umV NTC=%.1fC LED=%u LASER=%u PD=%s %umV/%umA CHG=%s TCPP=%s\r\n",
             pack_mv, cell1_mv, cell2_mv, ntc_c, (unsigned)led_mode, (unsigned)laser_on,
             pd_sink_ready() ? "contract" : "none",
             pd_sink_voltage_mv(), pd_sink_current_ma(),
             (chg.present && chg.charging) ? "charging" : "idle",
             tcpp_fault ? "fault" : "ok");
    send_text(buf);
}

static void jump_to_bootloader(void)
{
    __disable_irq();
    __HAL_RCC_USB_CLK_DISABLE();
    __HAL_RCC_UCPD1_CLK_DISABLE();
    HAL_Delay(20);
    typedef void (*pFunction)(void);
    uint32_t boot_base = 0x1FFF0000UL;
    uint32_t sp = *(volatile uint32_t *)boot_base;
    uint32_t pc = *(volatile uint32_t *)(boot_base + 4U);
    pFunction jump = (pFunction)pc;
    __set_MSP(sp);
    jump();
    while (1) {}
}

static void handle_command(char *line)
{
    if (strncmp(line, "help", 4) == 0) {
        send_text("cmds: status | led on|off|strobe|pwm N | laser on|off | bal auto|off|1|2 | dfu | reset\r\n");
    } else if (strncmp(line, "status", 6) == 0) {
        send_status();
    } else if (strncmp(line, "led ", 4) == 0) {
        char *arg = line + 4;
        if (strcmp(arg, "on") == 0) {
            led_mode = LED_MODE_ON;
        } else if (strcmp(arg, "off") == 0) {
            led_mode = LED_MODE_OFF;
        } else if (strcmp(arg, "strobe") == 0) {
            led_mode = LED_MODE_STROBE;
            strobe_phase = 1U;
        } else if (strncmp(arg, "pwm ", 4) == 0) {
            int v = atoi(arg + 4);
            if (v < 0) v = 0;
            if (v > 100) v = 100;
            led_manual_duty = (uint8_t)v;
            led_mode = LED_MODE_MANUAL;
        }
        led_apply();
    } else if (strncmp(line, "laser ", 6) == 0) {
        if (strcmp(line + 6, "on") == 0) laser_set(1U);
        else if (strcmp(line + 6, "off") == 0) laser_set(0U);
    } else if (strncmp(line, "bal ", 4) == 0) {
        if (strcmp(line + 4, "auto") == 0) bal_override = -1;
        else if (strcmp(line + 4, "off") == 0) bal_override = 0;
        else if (strcmp(line + 4, "1") == 0) bal_override = 1;
        else if (strcmp(line + 4, "2") == 0) bal_override = 2;
        balancing_update();
    } else if (strcmp(line, "dfu") == 0) {
        send_text("entering ROM DFU...\r\n");
        HAL_Delay(50);
        jump_to_bootloader();
    } else if (strcmp(line, "reset") == 0) {
        HAL_Delay(20);
        NVIC_SystemReset();
    } else if (line[0] != '\0') {
        send_text("unknown command; try help\r\n");
    }
}

static void usb_task(void)
{
    int c;
    while ((c = CDC_ReadByte()) >= 0) {
        if (c == '\r' || c == '\n') {
            if (cmd_len > 0U) {
                cmd_buf[cmd_len] = '\0';
                handle_command(cmd_buf);
                cmd_len = 0U;
            }
        } else if (cmd_len < sizeof(cmd_buf) - 1U) {
            cmd_buf[cmd_len++] = (char)c;
        }
    }
}

static void key_event_single(void)
{
    if (led_mode == LED_MODE_OFF) {
        led_mode = LED_MODE_ON;
    } else {
        led_mode = LED_MODE_OFF;
    }
    led_apply();
}

static void key_event_double(void)
{
    if (led_mode == LED_MODE_STROBE) {
        led_mode = LED_MODE_ON;
    } else {
        led_mode = LED_MODE_STROBE;
        strobe_phase = 1U;
    }
    led_apply();
}

static void key_event_long(void)
{
    laser_set(laser_on ? 0U : 1U);
}

static void key_task(void)
{
    uint32_t now = HAL_GetTick();
    uint8_t raw = (HAL_GPIO_ReadPin(KEY_PORT, KEY_PIN) == GPIO_PIN_RESET) ? 1U : 0U;
    if (raw != key_raw) {
        key_raw = raw;
        key_change_ms = now;
    }
    if (key_raw != key_stable && (now - key_change_ms) >= 20U) {
        key_stable = key_raw;
        if (key_stable) {
            key_down_ms = now;
            long_fired = 0U;
        } else {
            key_release_ms = now;
            if (!long_fired) {
                if (click_count == 0U) {
                    click_count = 1U;
                } else {
                    click_count = 0U;
                    key_event_double();
                }
            }
        }
    }
    if (key_stable && !long_fired && (now - key_down_ms) >= 800U) {
        long_fired = 1U;
        key_event_long();
    }
    if (click_count == 1U && !key_stable && (now - key_release_ms) >= 350U) {
        click_count = 0U;
        key_event_single();
    }
}

void app_key_irq(void)
{
    /* The key is polled with a debounce filter; the EXTI wake is optional. */
}

void app_init(void)
{
    laser_set(0U);
    led_mode = LED_MODE_OFF;
    led_set_duty(0U);
    HAL_GPIO_WritePin(CHG_CE_PORT, CHG_CE_PIN, GPIO_PIN_SET);
    HAL_GPIO_WritePin(BAL1_EN_PORT, BAL1_EN_PIN, GPIO_PIN_RESET);
    HAL_GPIO_WritePin(BAL2_EN_PORT, BAL2_EN_PIN, GPIO_PIN_RESET);

    bq25798_init(&hi2c1);
    bq25798_set_charge_voltage(8400U);
    bq25798_set_charge_current(2000U);
    bq25798_set_input_current(1500U);
    bq25798_set_vbus_ovp_12v();
    bq25798_enable_charge(false);

    sense_update();
    tcpp_fault = (HAL_GPIO_ReadPin(TCPP_FLT_PORT, TCPP_FLT_PIN) == GPIO_PIN_RESET) ? 1U : 0U;
    last_sense_ms = HAL_GetTick();
    last_charger_ms = last_sense_ms;
    last_pd_ms = last_sense_ms;
    last_status_ms = last_sense_ms;
    last_strobe_ms = last_sense_ms;
}

void app_task(void)
{
    uint32_t now = HAL_GetTick();

    key_task();
    usb_task();

    if ((now - last_sense_ms) >= 250U) {
        last_sense_ms = now;
        sense_update();
        tcpp_fault = (HAL_GPIO_ReadPin(TCPP_FLT_PORT, TCPP_FLT_PIN) == GPIO_PIN_RESET) ? 1U : 0U;
        led_apply();
    }
    if ((now - last_charger_ms) >= 500U) {
        last_charger_ms = now;
        charger_update();
    }
    if ((now - last_pd_ms) >= 200U) {
        last_pd_ms = now;
        pd_update();
    }
    if (led_mode == LED_MODE_STROBE && (now - last_strobe_ms) >= 50U) {
        last_strobe_ms = now;
        strobe_phase = strobe_phase ? 0U : 1U;
        led_apply();
    }
    if ((now - last_status_ms) >= 1000U) {
        last_status_ms = now;
        /* Keep the laser off on overtemperature or battery cutoff. */
        if (ntc_c >= NTC_SHUTDOWN_C || (pack_mv > 0U && pack_mv < PACK_CUTOFF_MV)) {
            if (laser_on) laser_set(0U);
        }
    }
}
