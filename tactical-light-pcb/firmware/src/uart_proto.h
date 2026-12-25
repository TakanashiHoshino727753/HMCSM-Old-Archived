#ifndef UART_PROTO_H
#define UART_PROTO_H

#include <stdint.h>

void uart_proto_init(void);
void uart_proto_task(void);
void uart_rx_push(uint8_t c);

#endif
