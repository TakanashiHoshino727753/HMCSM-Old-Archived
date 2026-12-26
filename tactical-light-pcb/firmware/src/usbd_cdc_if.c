#include "usbd_cdc_if.h"
#include "usbd_cdc.h"
#include <string.h>

#define APP_RX_DATA_SIZE  256U
#define APP_TX_DATA_SIZE  256U

static uint8_t UserRxBufferFS[64];
static uint8_t UserRing[APP_RX_DATA_SIZE];
static uint8_t UserTxBufferFS[APP_TX_DATA_SIZE];
static volatile uint16_t rx_head = 0U;
static volatile uint16_t rx_tail = 0U;
static volatile uint8_t tx_busy = 0U;
static USBD_HandleTypeDef *cdc_pdev = NULL;

static int8_t CDC_Init_FS(void)
{
    return USBD_OK;
}

static int8_t CDC_DeInit_FS(void)
{
    return USBD_OK;
}

static int8_t CDC_Control_FS(uint8_t cmd, uint8_t *pbuf, uint16_t length)
{
    (void)pbuf;
    (void)length;
    switch (cmd) {
    case CDC_SET_LINE_CODING:
    case CDC_GET_LINE_CODING:
    case CDC_SET_CONTROL_LINE_STATE:
        break;
    default:
        break;
    }
    return USBD_OK;
}

static int8_t CDC_Receive_FS(uint8_t *Buf, uint32_t *Len)
{
    for (uint32_t i = 0; i < *Len; i++) {
        uint16_t next = (uint16_t)((rx_head + 1U) % APP_RX_DATA_SIZE);
        if (next != rx_tail) {
            UserRing[rx_head] = Buf[i];
            rx_head = next;
        }
    }
    if (cdc_pdev) {
        USBD_CDC_SetRxBuffer(cdc_pdev, UserRxBufferFS);
        USBD_CDC_ReceivePacket(cdc_pdev);
    }
    return USBD_OK;
}

static int8_t CDC_TransmitCplt_FS(uint8_t *Buf, uint32_t *Len, uint8_t epnum)
{
    (void)Buf;
    (void)Len;
    (void)epnum;
    tx_busy = 0U;
    return USBD_OK;
}

void CDC_SetDevice(USBD_HandleTypeDef *pdev)
{
    cdc_pdev = pdev;
}

USBD_CDC_ItfTypeDef USBD_Interface_fops_FS = {
    CDC_Init_FS,
    CDC_DeInit_FS,
    CDC_Control_FS,
    CDC_Receive_FS,
    CDC_TransmitCplt_FS
};

uint8_t CDC_Transmit_FS(uint8_t *Buf, uint16_t Len)
{
    if (!cdc_pdev || tx_busy) return USBD_BUSY;
    if (Len > APP_TX_DATA_SIZE) Len = APP_TX_DATA_SIZE;
    memcpy(UserTxBufferFS, Buf, Len);
    tx_busy = 1U;
    USBD_CDC_SetTxBuffer(cdc_pdev, UserTxBufferFS, Len);
    if (USBD_CDC_TransmitPacket(cdc_pdev) != USBD_OK) {
        tx_busy = 0U;
        return USBD_FAIL;
    }
    return USBD_OK;
}

uint16_t CDC_Available(void)
{
    return (uint16_t)((rx_head + APP_RX_DATA_SIZE - rx_tail) % APP_RX_DATA_SIZE);
}

int CDC_ReadByte(void)
{
    if (rx_head == rx_tail) return -1;
    uint8_t b = UserRing[rx_tail];
    rx_tail = (uint16_t)((rx_tail + 1U) % APP_RX_DATA_SIZE);
    return (int)b;
}
