#include "board.h"
#include "pd_sink.h"
#include "stm32g0xx_ll_ucpd.h"
#include <string.h>

#ifndef USE_FULL_LL_DRIVER
#define USE_FULL_LL_DRIVER
#endif

#define PD_HEADER(msg_type, num_do, id) \
    ((uint16_t)(((msg_type) & 0x1FU) | 0x40U | (((id) & 0x7U) << 9) | (((num_do) & 0x7U) << 12)))

static volatile pd_state_t pd_state = PD_STATE_DETACHED;
static volatile uint16_t pd_voltage_mv = 5000U;
static volatile uint16_t pd_current_ma = 500U;
static volatile uint8_t pd_msg_id = 0U;
static volatile uint8_t pd_tx_busy = 0U;
static volatile uint32_t pd_last_ms = 0U;
static uint32_t pd_pdos[7];
static uint8_t pd_pdo_count = 0U;
static uint8_t pd_try_count = 0U;
static uint8_t pd_force_5v = 0U;

static void pd_send_raw(uint16_t header, const uint32_t *data, uint8_t num_do)
{
    if (pd_tx_busy) return;
    uint8_t buf[2 + 4 * 7];
    uint16_t len = 0;
    buf[len++] = (uint8_t)(header & 0xFFU);
    buf[len++] = (uint8_t)(header >> 8);
    for (uint8_t i = 0; i < num_do; i++) {
        buf[len++] = (uint8_t)(data[i] & 0xFFU);
        buf[len++] = (uint8_t)((data[i] >> 8) & 0xFFU);
        buf[len++] = (uint8_t)((data[i] >> 16) & 0xFFU);
        buf[len++] = (uint8_t)((data[i] >> 24) & 0xFFU);
    }
    pd_tx_busy = 1U;
    LL_UCPD_WriteTxOrderSet(UCPD1, LL_UCPD_ORDERED_SET_SOP);
    LL_UCPD_WriteTxPaySize(UCPD1, len);
    for (uint16_t i = 0; i < len; i++) {
        LL_UCPD_WriteData(UCPD1, buf[i]);
    }
    LL_UCPD_SendMessage(UCPD1);
}

static void pd_send_goodcrc(void)
{
    pd_send_raw(PD_HEADER(1U, 0U, pd_msg_id++), NULL, 0U);
}

static void pd_send_request(uint8_t pdo_pos, uint16_t current_ma)
{
    uint16_t code = current_ma / 10U;
    if (code > 500U) code = 500U;
    uint32_t rdo = (uint32_t)(pdo_pos & 0x7FU)
                 | ((uint32_t)code << 9)
                 | ((uint32_t)code << 19);
    uint16_t hdr = PD_HEADER(2U, 1U, pd_msg_id++);
    pd_send_raw(hdr, &rdo, 1U);
}

static uint8_t pd_select_pdo(uint16_t *mv, uint16_t *ma)
{
    uint8_t best = 0U;
    uint16_t best_mv = 0U;
    uint16_t best_ma = 0U;
    for (uint8_t i = 0; i < pd_pdo_count; i++) {
        uint32_t pdo = pd_pdos[i];
        if ((pdo & 0xC0000000U) != 0U) continue; /* fixed supply only */
        uint16_t v = (uint16_t)((pdo & 0x3FFU) * 50U);
        uint16_t c = (uint16_t)(((pdo >> 10) & 0x3FFU) * 10U);
        if (!pd_force_5v && v == 9000U && c >= 1500U) {
            best = (uint8_t)(i + 1U);
            best_mv = v;
            best_ma = (c > 2000U) ? 2000U : c;
            break;
        }
        if (v == 5000U && best == 0U) {
            best = (uint8_t)(i + 1U);
            best_mv = v;
            best_ma = (c > 2000U) ? 2000U : c;
        }
    }
    *mv = best_mv;
    *ma = best_ma;
    return best;
}

static void pd_handle_message(const uint8_t *buf, uint16_t len)
{
    if (len < 2U) return;
    uint16_t header = (uint16_t)buf[0] | ((uint16_t)buf[1] << 8);
    uint8_t msg_type = (uint8_t)(header & 0x1FU);
    uint8_t num_do = (uint8_t)((header >> 12) & 0x07U);

    if (num_do == 0U && msg_type == 1U) {
        return; /* GoodCRC */
    }
    if (num_do > 0U && msg_type == 1U) {
        /* Source_Capabilities */
        pd_pdo_count = (num_do > 7U) ? 7U : num_do;
        for (uint8_t i = 0; i < pd_pdo_count; i++) {
            uint16_t off = (uint16_t)(2U + 4U * i);
            if (off + 4U > len) break;
            pd_pdos[i] = (uint32_t)buf[off]
                       | ((uint32_t)buf[off + 1] << 8)
                       | ((uint32_t)buf[off + 2] << 16)
                       | ((uint32_t)buf[off + 3] << 24);
        }
        pd_try_count = 0U;
        pd_force_5v = 0U;
        pd_state = PD_STATE_SEND_REQUEST;
        return;
    }
    if (msg_type == 3U) { /* Accept */
        if (pd_state == PD_STATE_WAIT_ACCEPT) {
            pd_state = PD_STATE_WAIT_PSRDY;
            pd_last_ms = HAL_GetTick();
        }
        return;
    }
    if (msg_type == 4U) { /* Reject */
        if (pd_state == PD_STATE_WAIT_ACCEPT) {
            pd_force_5v = 1U;
            pd_state = PD_STATE_SEND_REQUEST;
            pd_last_ms = HAL_GetTick();
        }
        return;
    }
    if (msg_type == 12U) { /* Wait */
        if (pd_state == PD_STATE_WAIT_ACCEPT || pd_state == PD_STATE_WAIT_PSRDY) {
            pd_last_ms = HAL_GetTick();
        }
        return;
    }
    if (msg_type == 13U) { /* Soft_Reset */
        pd_state = PD_STATE_ATTACHED;
        pd_voltage_mv = 5000U;
        pd_current_ma = 500U;
        pd_try_count = 0U;
        pd_force_5v = 0U;
        return;
    }
    if (msg_type == 6U) { /* PS_RDY */
        if (pd_state == PD_STATE_WAIT_PSRDY) {
            pd_state = PD_STATE_CONTRACT;
            pd_last_ms = HAL_GetTick();
        }
        return;
    }
}

void pd_sink_irq_handler(void)
{
    uint32_t sr = UCPD1->SR;
    if (sr & UCPD_SR_RXMSGEND) {
        LL_UCPD_ClearFlag_RxMsgEnd(UCPD1);
        uint16_t len = (uint16_t)(UCPD1->RX_PAYSZ & 0x3FFU);
        if (len > 32U) len = 32U;
        uint8_t buf[32];
        for (uint16_t i = 0; i < len; i++) {
            buf[i] = (uint8_t)(UCPD1->RXDR & 0xFFU);
        }
        /* Acknowledge with GoodCRC before processing. */
        pd_send_goodcrc();
        pd_handle_message(buf, len);
    }
    if (sr & UCPD_SR_RXOVR) {
        LL_UCPD_ClearFlag_RxOvr(UCPD1);
    }
    if (sr & UCPD_SR_TXMSGSENT) {
        LL_UCPD_ClearFlag_TxMSGSENT(UCPD1);
        pd_tx_busy = 0U;
    }
    if (sr & UCPD_SR_TXMSGABT) {
        LL_UCPD_ClearFlag_TxMSGABT(UCPD1);
        pd_tx_busy = 0U;
    }
    if (sr & UCPD_SR_TXMSGDISC) {
        LL_UCPD_ClearFlag_TxMSGDISC(UCPD1);
        pd_tx_busy = 0U;
    }
    if (sr & (UCPD_SR_TYPECEVT1 | UCPD_SR_TYPECEVT2)) {
        LL_UCPD_ClearFlag_TypeCEventCC1(UCPD1);
        LL_UCPD_ClearFlag_TypeCEventCC2(UCPD1);
        uint32_t v1 = LL_UCPD_GetTypeCVstateCC1(UCPD1);
        uint32_t v2 = LL_UCPD_GetTypeCVstateCC2(UCPD1);
        if (v1 != 0U || v2 != 0U) {
            if (v2 != 0U && v1 == 0U) {
                LL_UCPD_SetCCPin(UCPD1, LL_UCPD_CCPIN_CC2);
            } else {
                LL_UCPD_SetCCPin(UCPD1, LL_UCPD_CCPIN_CC1);
            }
            if (pd_state == PD_STATE_DETACHED) {
                pd_state = PD_STATE_ATTACHED;
                pd_last_ms = HAL_GetTick();
            }
        } else {
            pd_state = PD_STATE_DETACHED;
            pd_voltage_mv = 5000U;
            pd_current_ma = 500U;
        }
    }
    if (sr & UCPD_SR_RXHRSTDET) {
        LL_UCPD_ClearFlag_RxHRST(UCPD1);
        pd_state = PD_STATE_ATTACHED;
        pd_voltage_mv = 5000U;
        pd_current_ma = 500U;
    }
}

void pd_sink_task(void)
{
    uint32_t now = HAL_GetTick();
    switch (pd_state) {
    case PD_STATE_ATTACHED:
        if (now - pd_last_ms > 300U && pd_try_count < 3U) {
            pd_last_ms = now;
            pd_try_count++;
        }
        break;
    case PD_STATE_SEND_REQUEST: {
        if (pd_tx_busy) break;
        uint16_t mv = 0U, ma = 0U;
        uint8_t pos = pd_select_pdo(&mv, &ma);
        if (pos == 0U) {
            pd_state = PD_STATE_ATTACHED;
            break;
        }
        pd_voltage_mv = mv;
        pd_current_ma = ma;
        pd_send_request(pos, ma);
        pd_state = PD_STATE_WAIT_ACCEPT;
        pd_last_ms = now;
        break;
    }
    case PD_STATE_WAIT_ACCEPT:
        if (now - pd_last_ms > 1000U) {
            pd_try_count++;
            if (pd_try_count >= 3U) pd_force_5v = 1U;
            pd_state = PD_STATE_SEND_REQUEST;
            pd_last_ms = now;
        }
        break;
    case PD_STATE_WAIT_PSRDY:
        if (now - pd_last_ms > 1500U) {
            pd_try_count++;
            if (pd_try_count >= 3U) pd_force_5v = 1U;
            pd_state = PD_STATE_SEND_REQUEST;
            pd_last_ms = now;
        }
        break;
    case PD_STATE_CONTRACT:
        break;
    default:
        break;
    }
}

void pd_sink_init(void)
{
    __HAL_RCC_UCPD1_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();

    GPIO_InitTypeDef gpio = {0};
    gpio.Mode = GPIO_MODE_ANALOG;
    gpio.Pull = GPIO_NOPULL;
    gpio.Pin = UCPD_CC1_PIN | UCPD_DBCC1_PIN | UCPD_DBCC2_PIN;
    HAL_GPIO_Init(GPIOA, &gpio);
    gpio.Pin = UCPD_CC2_PIN;
    HAL_GPIO_Init(GPIOB, &gpio);

    LL_UCPD_InitTypeDef init;
    LL_UCPD_StructInit(&init);
    init.psc_ucpdclk = LL_UCPD_PSC_DIV2;
    init.transwin = 0x07U;
    init.IfrGap = 0x10U;
    init.HbitClockDiv = 0x0DU;
    (void)LL_UCPD_Init(UCPD1, &init);

    LL_UCPD_Disable(UCPD1);
    LL_UCPD_SetSNKRole(UCPD1);
    LL_UCPD_SetRpResistor(UCPD1, LL_UCPD_RESISTOR_NONE);
    LL_UCPD_SetccEnable(UCPD1, LL_UCPD_CCENABLE_CC1CC2);
    LL_UCPD_RxFilterEnable(UCPD1);
    LL_UCPD_Enable(UCPD1);
    LL_UCPD_TypeCDetectionCC1Enable(UCPD1);
    LL_UCPD_TypeCDetectionCC2Enable(UCPD1);
    LL_UCPD_EnableIT_RxMsgEnd(UCPD1);
    LL_UCPD_EnableIT_RxOvr(UCPD1);
    LL_UCPD_EnableIT_TxMSGSENT(UCPD1);
    LL_UCPD_EnableIT_TxMSGABT(UCPD1);
    LL_UCPD_EnableIT_TxMSGDISC(UCPD1);
    LL_UCPD_EnableIT_TypeCEventCC1(UCPD1);
    LL_UCPD_EnableIT_TypeCEventCC2(UCPD1);
    LL_UCPD_EnableIT_RxHRST(UCPD1);

    HAL_NVIC_SetPriority(USB_UCPD1_2_IRQn, 2, 0);
    HAL_NVIC_EnableIRQ(USB_UCPD1_2_IRQn);
}

pd_state_t pd_sink_state(void) { return pd_state; }
uint16_t pd_sink_voltage_mv(void) { return pd_voltage_mv; }
uint16_t pd_sink_current_ma(void) { return pd_current_ma; }
bool pd_sink_ready(void) { return pd_state == PD_STATE_CONTRACT; }
