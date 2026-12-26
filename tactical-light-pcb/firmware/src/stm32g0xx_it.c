#include "stm32g0xx_hal.h"
#include "pd_sink.h"

extern PCD_HandleTypeDef hpcd_USB_DRD_FS;

void NMI_Handler(void) { while (1) {} }
void HardFault_Handler(void) { while (1) {} }
void SVC_Handler(void) {}
void PendSV_Handler(void) {}
void SysTick_Handler(void) { HAL_IncTick(); }

void USB_UCPD1_2_IRQHandler(void)
{
    HAL_PCD_IRQHandler(&hpcd_USB_DRD_FS);
    pd_sink_irq_handler();
}
