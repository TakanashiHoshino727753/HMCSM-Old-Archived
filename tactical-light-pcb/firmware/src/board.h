#ifndef BOARD_H
#define BOARD_H

#include "stm32g0xx_hal.h"

/* ---------------- Pin map (matches hardware/kicad schematic) ---------------- */
/* Light driver: LM3409 EN / PWM */
#define LED_PWM_PORT        GPIOA
#define LED_PWM_PIN         GPIO_PIN_0

/* ADC inputs */
#define CELL1_ADC_PORT      GPIOA
#define CELL1_ADC_PIN       GPIO_PIN_1
#define PACK_ADC_PORT       GPIOA
#define PACK_ADC_PIN        GPIO_PIN_2
#define NTC_ADC_PORT        GPIOA
#define NTC_ADC_PIN         GPIO_PIN_3
#define VBUS_ADC_PORT       GPIOB
#define VBUS_ADC_PIN        GPIO_PIN_2

/* 4 battery gauge LEDs (active high) */
#define LED1_PORT           GPIOA
#define LED1_PIN            GPIO_PIN_4
#define LED2_PORT           GPIOA
#define LED2_PIN            GPIO_PIN_5
#define LED3_PORT           GPIOA
#define LED3_PIN            GPIO_PIN_6
#define LED4_PORT           GPIOA
#define LED4_PIN            GPIO_PIN_7

/* Button / remote jack (active low) */
#define BTN_PORT            GPIOB
#define BTN_PIN             GPIO_PIN_0
#define REMOTE_PORT         GPIOB
#define REMOTE_PIN          GPIO_PIN_1

/* BQ25798 control */
#define CHG_CE_PORT         GPIOB
#define CHG_CE_PIN          GPIO_PIN_10
#define CHG_INT_PORT        GPIOB
#define CHG_INT_PIN         GPIO_PIN_8
#define CHG_STAT_PORT       GPIOB
#define CHG_STAT_PIN        GPIO_PIN_9

/* Balance bleeds */
#define BAL1_EN_PORT        GPIOB
#define BAL1_EN_PIN         GPIO_PIN_11
#define BAL2_EN_PORT        GPIOB
#define BAL2_EN_PIN         GPIO_PIN_12

/* Laser */
#define LASER_EN_PORT       GPIOB
#define LASER_EN_PIN        GPIO_PIN_4
#define LASER_PWR_PORT      GPIOB
#define LASER_PWR_PIN       GPIO_PIN_5

/* I2C1 to BQ25798 */
#define I2C_SCL_PORT        GPIOB
#define I2C_SCL_PIN         GPIO_PIN_6
#define I2C_SDA_PORT        GPIOB
#define I2C_SDA_PIN         GPIO_PIN_7

/* UCPD2 CC pins (USB-C PD) */
#define UCPD_CC1_PIN        GPIO_PIN_0   /* PD0 */
#define UCPD_CC2_PIN        GPIO_PIN_2   /* PD2 */

#endif /* BOARD_H */
