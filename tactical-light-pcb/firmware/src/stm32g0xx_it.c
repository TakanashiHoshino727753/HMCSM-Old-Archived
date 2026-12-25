#include "stm32g0xx_it.h"
#include "stm32g0xx_hal.h"
#include "pd_sink.h"

extern UART_HandleTypeDef huart1;

void NMI_Handler(void)
{
  while (1) {}
}

void HardFault_Handler(void)
{
  while (1) {}
}

void SVC_Handler(void)
{
}

void PendSV_Handler(void)
{
}

void SysTick_Handler(void)
{
  HAL_IncTick();
}

void USART1_IRQHandler(void)
{
  HAL_UART_IRQHandler(&huart1);
}

void UCPD1_2_IRQHandler(void)
{
  pd_irq_handler();
}
