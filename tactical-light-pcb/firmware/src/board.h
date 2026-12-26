#ifndef BOARD_H
#define BOARD_H

#include "stm32g0xx_hal.h"

/* Status LEDs, active high through 1 kOhm resistors. */
#define LED_RED_PORT      GPIOA
#define LED_RED_PIN       GPIO_PIN_4
#define LED_YEL_PORT      GPIOA
#define LED_YEL_PIN       GPIO_PIN_5
#define LED_GRN1_PORT     GPIOA
#define LED_GRN1_PIN      GPIO_PIN_6
#define LED_GRN2_PORT     GPIOA
#define LED_GRN2_PIN      GPIO_PIN_7

/* Single-button input and laser enable. */
#define KEY_PORT          GPIOB
#define KEY_PIN           GPIO_PIN_0
#define LASER_EN_PORT     GPIOB
#define LASER_EN_PIN      GPIO_PIN_9

/* BQ25798 charger control / I2C. */
#define CHG_SCL_PORT      GPIOB
#define CHG_SCL_PIN       GPIO_PIN_6
#define CHG_SDA_PORT      GPIOB
#define CHG_SDA_PIN       GPIO_PIN_7
#define CHG_INT_PORT      GPIOB
#define CHG_INT_PIN       GPIO_PIN_1
#define CHG_STAT_PORT     GPIOB
#define CHG_STAT_PIN      GPIO_PIN_8
#define CHG_CE_PORT       GPIOB
#define CHG_CE_PIN        GPIO_PIN_2
#define CHG_QON_PORT      GPIOB
#define CHG_QON_PIN       GPIO_PIN_12

/* Cell balancing enables. */
#define BAL1_EN_PORT      GPIOB
#define BAL1_EN_PIN       GPIO_PIN_10
#define BAL2_EN_PORT      GPIOB
#define BAL2_EN_PIN       GPIO_PIN_11

/* Analog inputs. */
#define ADC_CELL1_PORT    GPIOA
#define ADC_CELL1_PIN     GPIO_PIN_1
#define ADC_TOTAL_PORT    GPIOA
#define ADC_TOTAL_PIN     GPIO_PIN_2
#define NTC_PORT          GPIOA
#define NTC_PIN           GPIO_PIN_3
#define ADC_CELL1_CH     ADC_CHANNEL_1
#define ADC_TOTAL_CH     ADC_CHANNEL_2
#define ADC_NTC_CH       ADC_CHANNEL_3

/* LED driver enable / PWM. */
#define LED_PWM_PORT      GPIOA
#define LED_PWM_PIN       GPIO_PIN_0
#define LED_PWM_TIM       TIM2
#define LED_PWM_TIM_CH    TIM_CHANNEL_1

/* USB Type-C / PD. */
#define UCPD_CC1_PORT     GPIOA
#define UCPD_CC1_PIN      GPIO_PIN_8
#define UCPD_CC2_PORT     GPIOB
#define UCPD_CC2_PIN      GPIO_PIN_15
#define UCPD_DBCC1_PORT   GPIOA
#define UCPD_DBCC1_PIN    GPIO_PIN_9
#define UCPD_DBCC2_PORT   GPIOA
#define UCPD_DBCC2_PIN    GPIO_PIN_10
#define TCPP_DB_PORT      GPIOB
#define TCPP_DB_PIN       GPIO_PIN_13
#define TCPP_FLT_PORT     GPIOB
#define TCPP_FLT_PIN      GPIO_PIN_14

/* Battery / temperature thresholds. */
#define PACK_WARN_MV      6600U
#define PACK_CUTOFF_MV    6000U
#define NTC_DERATE_C      75.0f
#define NTC_SHUTDOWN_C    90.0f
#define BAL_START_MV      30U
#define BAL_STOP_MV       10U

void Error_Handler(void);

#endif /* BOARD_H */
