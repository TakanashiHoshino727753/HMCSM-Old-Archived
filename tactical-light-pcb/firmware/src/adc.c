#include "adc.h"
#include "board.h"
#include <math.h>

ADC_HandleTypeDef hadc1;

void adc_init(void)
{
  __HAL_RCC_ADC_CLK_ENABLE();
  hadc1.Instance = ADC1;
  hadc1.Init.ClockPrescaler = ADC_CLOCK_SYNC_PCLK_DIV4;
  hadc1.Init.Resolution = ADC_RESOLUTION_12B;
  hadc1.Init.DataAlign = ADC_DATAALIGN_RIGHT;
  hadc1.Init.ScanConvMode = ADC_SCAN_DISABLE;
  hadc1.Init.EOCSelection = ADC_EOC_SINGLE_CONV;
  hadc1.Init.LowPowerAutoWait = DISABLE;
  hadc1.Init.LowPowerAutoPowerOff = DISABLE;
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
  if (HAL_ADC_Init(&hadc1) != HAL_OK)
  {
    while (1) {}
  }
  HAL_ADCEx_Calibration_Start(&hadc1);
}

uint16_t adc_read_raw(uint32_t channel)
{
  ADC_ChannelConfTypeDef s = {0};
  s.Channel = channel;
  s.Rank = ADC_REGULAR_RANK_1;
  s.SamplingTime = ADC_SAMPLETIME_160CYCLES_5;
  HAL_ADC_ConfigChannel(&hadc1, &s);
  HAL_ADC_Start(&hadc1);
  if (HAL_ADC_PollForConversion(&hadc1, 10) != HAL_OK)
  {
    return 0;
  }
  uint16_t v = (uint16_t)HAL_ADC_GetValue(&hadc1);
  HAL_ADC_Stop(&hadc1);
  return v;
}

static uint32_t raw_to_mv(uint16_t raw)
{
  return ((uint32_t)raw * 3300UL + 2047UL) / 4095UL;
}

uint16_t adc_cell1_mv(void)
{
  /* BM / 100k / 100k -> divide by 2 */
  return (uint16_t)(raw_to_mv(adc_read_raw(ADC_CHANNEL_1)) * 2UL);
}

uint16_t adc_pack_mv(void)
{
  /* VBAT+ / 100k / 47k -> ratio 147/47 */
  uint32_t mv = raw_to_mv(adc_read_raw(ADC_CHANNEL_2));
  return (uint16_t)((mv * 147UL + 23UL) / 47UL);
}

uint16_t adc_vbus_mv(void)
{
  /* USB_VBUS / 100k / 22k -> ratio 122/22 */
  uint32_t mv = raw_to_mv(adc_read_raw(ADC_CHANNEL_10));
  return (uint16_t)((mv * 122UL + 11UL) / 22UL);
}

uint16_t adc_ntc_mv(void)
{
  return (uint16_t)raw_to_mv(adc_read_raw(ADC_CHANNEL_3));
}

int16_t adc_ntc_temp_c(int *fault)
{
  uint32_t mv = adc_ntc_mv();
  if (fault) *fault = 0;
  if (mv < 30 || mv > 3270)
  {
    if (fault) *fault = 1;
    return 100;
  }
  /* 10k pull-up to 3.3V, NTC to GND */
  float r = 10000.0f * (float)mv / (3300.0f - (float)mv);
  if (r < 500.0f || r > 200000.0f)
  {
    if (fault) *fault = 1;
    return 100;
  }
  /* 10k NTC, B=3435 */
  float inv_t = 1.0f / 298.15f + (1.0f / 3435.0f) * logf(r / 10000.0f);
  float t = 1.0f / inv_t - 273.15f;
  return (int16_t)t;
}
