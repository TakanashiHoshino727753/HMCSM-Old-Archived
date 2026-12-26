#include "adc.h"
#include "board.h"
#include <math.h>

static ADC_HandleTypeDef hadc1;

void adc_init(void)
{
    __HAL_RCC_ADC_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();

    GPIO_InitTypeDef gpio = {0};
    gpio.Pin = ADC_CELL1_PIN | ADC_TOTAL_PIN | NTC_PIN;
    gpio.Mode = GPIO_MODE_ANALOG;
    gpio.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &gpio);

    hadc1.Instance = ADC1;
    hadc1.Init.ClockPrescaler = ADC_CLOCK_SYNC_PCLK_DIV2;
    hadc1.Init.Resolution = ADC_RESOLUTION_12B;
    hadc1.Init.DataAlign = ADC_DATAALIGN_RIGHT;
    hadc1.Init.ScanConvMode = ADC_SCAN_DISABLE;
    hadc1.Init.EOCSelection = ADC_EOC_SINGLE_CONV;
    hadc1.Init.LowPowerAutoWait = DISABLE;
    hadc1.Init.ContinuousConvMode = DISABLE;
    hadc1.Init.NbrOfConversion = 1;
    hadc1.Init.DiscontinuousConvMode = DISABLE;
    hadc1.Init.ExternalTrigConv = ADC_SOFTWARE_START;
    hadc1.Init.ExternalTrigConvEdge = ADC_EXTERNALTRIGCONVEDGE_NONE;
    hadc1.Init.DMAContinuousRequests = DISABLE;
    hadc1.Init.Overrun = ADC_OVR_DATA_OVERWRITTEN;
    hadc1.Init.SamplingTimeCommon1 = ADC_SAMPLETIME_160CYCLES_5;
    hadc1.Init.SamplingTimeCommon2 = ADC_SAMPLETIME_160CYCLES_5;
    hadc1.Init.OversamplingMode = DISABLE;
    hadc1.Init.TriggerFrequencyMode = ADC_TRIGGER_FREQ_HIGH;
    if (HAL_ADC_Init(&hadc1) != HAL_OK) {
        Error_Handler();
    }
    HAL_ADCEx_Calibration_Start(&hadc1);
}

uint16_t adc_read_raw(uint32_t channel)
{
    ADC_ChannelConfTypeDef cfg = {0};
    cfg.Channel = channel;
    cfg.Rank = ADC_REGULAR_RANK_1;
    cfg.SamplingTime = ADC_SAMPLETIME_160CYCLES_5;
    if (HAL_ADC_ConfigChannel(&hadc1, &cfg) != HAL_OK) {
        return 0;
    }
    if (HAL_ADC_Start(&hadc1) != HAL_OK) {
        return 0;
    }
    if (HAL_ADC_PollForConversion(&hadc1, 5) != HAL_OK) {
        HAL_ADC_Stop(&hadc1);
        return 0;
    }
    uint16_t raw = (uint16_t)HAL_ADC_GetValue(&hadc1);
    HAL_ADC_Stop(&hadc1);
    return raw;
}

static uint16_t raw_to_divider_mv(uint16_t raw)
{
    /* 100 k / 33 k divider: Vbat = Vadc * 133 / 33. */
    uint32_t mv = ((uint32_t)raw * 3300U * 133U) / (4095U * 33U);
    return (uint16_t)mv;
}

uint16_t adc_pack_mv(void)
{
    return raw_to_divider_mv(adc_read_raw(ADC_TOTAL_CH));
}

uint16_t adc_cell1_mv(void)
{
    return raw_to_divider_mv(adc_read_raw(ADC_CELL1_CH));
}

float adc_ntc_celsius(void)
{
    uint16_t raw = adc_read_raw(ADC_NTC_CH);
    if (raw < 16U) raw = 16U;
    if (raw > 4079U) raw = 4079U;
    /* 10 k pull-up from 3.3 V to NTC; 10 k NTC to GND. */
    float r_ntc = 10000.0f * (float)raw / (4095.0f - (float)raw);
    const float r0 = 10000.0f;
    const float t0 = 298.15f;
    const float beta = 3950.0f;
    float inv_t = (1.0f / t0) + (logf(r_ntc / r0) / beta);
    return (1.0f / inv_t) - 273.15f;
}
