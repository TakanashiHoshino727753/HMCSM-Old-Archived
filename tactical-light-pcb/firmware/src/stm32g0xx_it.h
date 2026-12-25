#ifndef STM32G0XX_IT_H
#define STM32G0XX_IT_H

void NMI_Handler(void);
void HardFault_Handler(void);
void SVC_Handler(void);
void PendSV_Handler(void);
void SysTick_Handler(void);
void USART1_IRQHandler(void);
void UCPD1_2_IRQHandler(void);

#endif
