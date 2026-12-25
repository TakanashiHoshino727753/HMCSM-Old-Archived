#include "pd_sink.h"
#include "stm32g0xx_hal.h"
#include "stm32g0xx_ll_ucpd.h"
#include <string.h>

/* Minimal USB PD 2.0/3.0 sink using STM32G0 UCPD2 LL.
 * Requests 9V/2A when advertised, otherwise falls back to 5V.
 */

#define PD_HEADER(ndo, msgid, spec, msgtype) \
  ((((uint32_t)(ndo) & 0xFU) << 12) | (((uint32_t)(msgid) & 0x7U) << 9) | \
   (((uint32_t)(spec) & 0x3U) << 6) | ((uint32_t)(msgtype) & 0x1FU))

typedef enum
{
  PD_DETACHED = 0,
  PD_ATTACHED,
  PD_WAIT_SRC_CAP,
  PD_SEND_REQUEST,
  PD_WAIT_ACCEPT,
  PD_WAIT_PS_RDY,
  PD_READY,
  PD_FALLBACK_5V
} pd_state_t;

static volatile pd_state_t s_state = PD_DETACHED;
static volatile uint8_t s_cc_pin = 0; /* 0 = CC1, 1 = CC2 */
static volatile uint8_t s_src_msgid = 0;
static volatile uint8_t s_req_msgid = 0;
static volatile uint16_t s_req_mv = 5000;
static volatile uint16_t s_req_ma = 2000;
static volatile uint32_t s_last_rx_ms = 0;
static volatile uint32_t s_state_ms = 0;
static volatile uint8_t s_retry = 0;
static volatile uint8_t s_pend_pos = 0;
static volatile uint8_t s_pend_msgid = 0;
static volatile uint8_t s_pend_spec = 0;
static volatile uint16_t s_pend_ma = 0;

static volatile uint8_t rx_buf[64];
static volatile uint8_t rx_len = 0;
static uint8_t tx_buf[64];
static volatile uint8_t tx_len = 0;
static volatile uint8_t tx_idx = 0;
static volatile uint8_t tx_busy = 0;

static void pd_send_raw(const uint8_t *buf, uint8_t len)
{
  if (len > sizeof(tx_buf)) return;
  if (tx_busy)
  {
    return;
  }
  memcpy(tx_buf, buf, len);
  tx_len = len;
  tx_idx = 0;
  tx_busy = 1;
  LL_UCPD_WriteTxOrderSet(UCPD2, LL_UCPD_ORDERED_SET_SOP);
  LL_UCPD_WriteTxPaySize(UCPD2, len);
  LL_UCPD_SendMessage(UCPD2);
}

static void pd_send_msg(uint16_t header, const uint32_t *data, uint8_t ndo)
{
  uint8_t buf[2 + 4 * 7 + 4];
  uint8_t n = 0;
  buf[n++] = (uint8_t)(header & 0xFF);
  buf[n++] = (uint8_t)(header >> 8);
  for (uint8_t i = 0; i < ndo && i < 7; i++)
  {
    buf[n++] = (uint8_t)(data[i] & 0xFF);
    buf[n++] = (uint8_t)((data[i] >> 8) & 0xFF);
    buf[n++] = (uint8_t)((data[i] >> 16) & 0xFF);
    buf[n++] = (uint8_t)((data[i] >> 24) & 0xFF);
  }
  /* UCPD hardware appends and checks the USB-PD CRC32 automatically. */
  pd_send_raw(buf, n);
}

static void pd_send_goodcrc(uint8_t msgid, uint8_t spec)
{
  uint16_t hdr = (uint16_t)PD_HEADER(0, msgid, spec, 1);
  pd_send_msg(hdr, NULL, 0);
}

static void pd_send_request(uint8_t msgid, uint8_t spec, uint8_t pos, uint16_t current_ma)
{
  uint16_t op = (uint16_t)(current_ma / 10);
  uint32_t rdo = ((uint32_t)pos << 28) | ((uint32_t)op << 10) | op;
  uint16_t hdr = (uint16_t)PD_HEADER(1, msgid, spec, 2);
  pd_send_msg(hdr, &rdo, 1);
  s_req_msgid = msgid;
}

static void pd_handle_src_cap(const uint8_t *buf, uint8_t ndo, uint8_t msgid, uint8_t spec)
{
  uint8_t best_pos = 0;
  uint16_t best_mv = 5000;
  uint16_t best_ma = 1000;
  uint8_t fallback_pos = 0;
  uint16_t fallback_ma = 1000;

  for (uint8_t i = 0; i < ndo && i < 7; i++)
  {
    uint32_t pdo = (uint32_t)buf[2 + 4 * i] |
                   ((uint32_t)buf[3 + 4 * i] << 8) |
                   ((uint32_t)buf[4 + 4 * i] << 16) |
                   ((uint32_t)buf[5 + 4 * i] << 24);
    if ((pdo & 0xC0000000UL) != 0) continue; /* fixed supply only */
    uint16_t mv = (uint16_t)(((pdo >> 10) & 0x3FFU) * 50U);
    uint16_t ma = (uint16_t)((pdo & 0x3FFU) * 10U);
    if (mv == 5000 && fallback_pos == 0)
    {
      fallback_pos = i + 1;
      fallback_ma = ma;
    }
    if (mv == 9000 && ma >= 1500)
    {
      best_pos = i + 1;
      best_mv = mv;
      best_ma = ma;
      break;
    }
  }

  if (best_pos == 0 && fallback_pos != 0)
  {
    best_pos = fallback_pos;
    best_mv = 5000;
    best_ma = fallback_ma;
  }
  if (best_pos == 0)
  {
    s_state = PD_FALLBACK_5V;
    return;
  }

  s_src_msgid = msgid;
  s_req_mv = best_mv;
  s_req_ma = (best_ma >= 2000) ? 2000 : best_ma;
  if (s_req_ma < 500) s_req_ma = 500;
  s_pend_pos = best_pos;
  s_pend_msgid = (uint8_t)((msgid + 1U) & 0x7U);
  s_pend_spec = spec;
  s_pend_ma = s_req_ma;
  s_state = PD_SEND_REQUEST;
  s_retry = 0;
}

static void pd_process_rx(void)
{
  uint8_t len = rx_len;
  rx_len = 0;
  if (len < 2)
  {
    return;
  }
  /* UCPD hardware strips/checks CRC; RXDR contains header + data objects. */
  uint16_t hdr = (uint16_t)rx_buf[0] | ((uint16_t)rx_buf[1] << 8);
  uint8_t ndo = (uint8_t)((hdr >> 12) & 0x0F);
  uint8_t msgid = (uint8_t)((hdr >> 9) & 0x07);
  uint8_t spec = (uint8_t)((hdr >> 6) & 0x03);
  uint8_t msgtype = (uint8_t)(hdr & 0x1F);
  s_last_rx_ms = HAL_GetTick();

  /* GoodCRC is a control message with NDO=0 and type 1 */
  if (msgtype == 1 && ndo == 0)
  {
    return;
  }

  pd_send_goodcrc(msgid, spec);

  if (msgtype == 1 && ndo >= 1)
  {
    /* Source_Capabilities */
    pd_handle_src_cap((const uint8_t *)rx_buf, ndo, msgid, spec);
  }
  else if (msgtype == 2 && ndo == 0)
  {
    /* Accept */
    if (s_state == PD_WAIT_ACCEPT)
    {
      s_state = PD_WAIT_PS_RDY;
      s_state_ms = HAL_GetTick();
    }
  }
  else if (msgtype == 3 && ndo == 0)
  {
    /* Reject */
    s_state = PD_WAIT_SRC_CAP;
    s_retry++;
  }
  else if (msgtype == 4 && ndo == 0)
  {
    /* PS_RDY */
    if (s_state == PD_WAIT_PS_RDY)
    {
      s_state = PD_READY;
    }
  }
  else if (msgtype == 10 && ndo == 0)
  {
    /* Wait */
    if (s_state == PD_WAIT_ACCEPT)
    {
      s_state_ms = HAL_GetTick();
    }
  }
  else if (msgtype == 11 && ndo == 0)
  {
    /* Soft Reset */
    s_state = PD_ATTACHED;
    s_src_msgid = 0;
  }
}

void pd_irq_handler(void)
{
  if (LL_UCPD_IsActiveFlag_RxNE(UCPD2))
  {
    uint8_t b = (uint8_t)LL_UCPD_ReadData(UCPD2);
    if (rx_len < sizeof(rx_buf))
    {
      rx_buf[rx_len++] = b;
    }
  }
  if (LL_UCPD_IsActiveFlag_RxMsgEnd(UCPD2))
  {
    LL_UCPD_ClearFlag_RxMsgEnd(UCPD2);
    if (LL_UCPD_IsActiveFlag_RxErr(UCPD2))
    {
      rx_len = 0;
    }
    else
    {
      pd_process_rx();
    }
  }
  if (LL_UCPD_IsActiveFlag_RxOvr(UCPD2))
  {
    LL_UCPD_ClearFlag_RxOvr(UCPD2);
    rx_len = 0;
  }
  if (LL_UCPD_IsActiveFlag_RxHRST(UCPD2))
  {
    LL_UCPD_ClearFlag_RxHRST(UCPD2);
    s_state = PD_ATTACHED;
    s_src_msgid = 0;
  }
  if (LL_UCPD_IsActiveFlag_RxOrderSet(UCPD2))
  {
    LL_UCPD_ClearFlag_RxOrderSet(UCPD2);
  }
  if (LL_UCPD_IsActiveFlag_TxIS(UCPD2))
  {
    if (tx_idx < tx_len)
    {
      LL_UCPD_WriteData(UCPD2, tx_buf[tx_idx++]);
    }
    else
    {
      LL_UCPD_WriteData(UCPD2, 0);
    }
  }
  if (LL_UCPD_IsActiveFlag_TxMSGSENT(UCPD2))
  {
    LL_UCPD_ClearFlag_TxMSGSENT(UCPD2);
    tx_busy = 0;
  }
  if (LL_UCPD_IsActiveFlag_TxMSGABT(UCPD2))
  {
    LL_UCPD_ClearFlag_TxMSGABT(UCPD2);
    tx_busy = 0;
  }
  if (LL_UCPD_IsActiveFlag_TxMSGDISC(UCPD2))
  {
    LL_UCPD_ClearFlag_TxMSGDISC(UCPD2);
    tx_busy = 0;
  }
  if (LL_UCPD_IsActiveFlag_TxUND(UCPD2))
  {
    LL_UCPD_ClearFlag_TxUND(UCPD2);
    tx_busy = 0;
  }
  if (LL_UCPD_IsActiveFlag_TypeCEventCC1(UCPD2))
  {
    LL_UCPD_ClearFlag_TypeCEventCC1(UCPD2);
  }
  if (LL_UCPD_IsActiveFlag_TypeCEventCC2(UCPD2))
  {
    LL_UCPD_ClearFlag_TypeCEventCC2(UCPD2);
  }
}

void pd_init(void)
{
  LL_UCPD_InitTypeDef init;
  LL_UCPD_StructInit(&init);
  LL_UCPD_Init(UCPD2, &init);
  LL_UCPD_SetSNKRole(UCPD2);
  LL_UCPD_SetccEnable(UCPD2, LL_UCPD_CCENABLE_CC1CC2);
  LL_UCPD_SetRxOrderSet(UCPD2, LL_UCPD_ORDERSET_SOP);
  LL_UCPD_SetRxMode(UCPD2, LL_UCPD_RXMODE_NORMAL);
  LL_UCPD_RxEnable(UCPD2);

  LL_UCPD_EnableIT_RxNE(UCPD2);
  LL_UCPD_EnableIT_RxMsgEnd(UCPD2);
  LL_UCPD_EnableIT_RxOvr(UCPD2);
  LL_UCPD_EnableIT_RxHRST(UCPD2);
  LL_UCPD_EnableIT_RxOrderSet(UCPD2);
  LL_UCPD_EnableIT_TxIS(UCPD2);
  LL_UCPD_EnableIT_TxMSGSENT(UCPD2);
  LL_UCPD_EnableIT_TxMSGDISC(UCPD2);
  LL_UCPD_EnableIT_TxMSGABT(UCPD2);
  LL_UCPD_EnableIT_TxUND(UCPD2);
  LL_UCPD_EnableIT_TypeCEventCC1(UCPD2);
  LL_UCPD_EnableIT_TypeCEventCC2(UCPD2);

  HAL_NVIC_SetPriority(UCPD1_2_IRQn, 2, 0);
  HAL_NVIC_EnableIRQ(UCPD1_2_IRQn);
  LL_UCPD_Enable(UCPD2);
}

void pd_task(void)
{
  uint32_t now = HAL_GetTick();
  uint32_t v1 = LL_UCPD_GetTypeCVstateCC1(UCPD2);
  uint32_t v2 = LL_UCPD_GetTypeCVstateCC2(UCPD2);
  int attached = (v1 != LL_UCPD_SNK_CC1_VOPEN) || (v2 != LL_UCPD_SNK_CC2_VOPEN);

  if (!attached)
  {
    if (s_state != PD_DETACHED)
    {
      s_state = PD_DETACHED;
      s_req_mv = 0;
      s_req_ma = 0;
    }
    return;
  }

  if (s_state == PD_DETACHED)
  {
    if (v1 != LL_UCPD_SNK_CC1_VOPEN)
    {
      s_cc_pin = 0;
      LL_UCPD_SetCCPin(UCPD2, LL_UCPD_CCPIN_CC1);
    }
    else
    {
      s_cc_pin = 1;
      LL_UCPD_SetCCPin(UCPD2, LL_UCPD_CCPIN_CC2);
    }
    s_state = PD_ATTACHED;
    s_retry = 0;
  }

  if (s_state == PD_SEND_REQUEST && !tx_busy)
  {
    pd_send_request(s_pend_msgid, s_pend_spec, s_pend_pos, s_pend_ma);
    s_state = PD_WAIT_ACCEPT;
    s_state_ms = now;
  }
  if (s_state == PD_WAIT_ACCEPT && (now - s_state_ms) > 120U)
  {
    if (s_retry < 2)
    {
      s_retry++;
      s_state = PD_ATTACHED;
    }
    else
    {
      s_state = PD_FALLBACK_5V;
    }
  }
  if (s_state == PD_WAIT_PS_RDY && (now - s_state_ms) > 600U)
  {
    s_state = PD_FALLBACK_5V;
  }
  if (s_state == PD_ATTACHED || s_state == PD_WAIT_SRC_CAP)
  {
    s_state = PD_WAIT_SRC_CAP;
  }
}

int pd_attached(void)
{
  return s_state != PD_DETACHED;
}

int pd_ready(void)
{
  return s_state == PD_READY;
}

uint16_t pd_voltage_mv(void)
{
  if (s_state == PD_READY) return s_req_mv;
  if (s_state == PD_FALLBACK_5V) return 5000;
  return 0;
}

uint16_t pd_current_ma(void)
{
  if (s_state == PD_READY) return s_req_ma;
  return 0;
}
