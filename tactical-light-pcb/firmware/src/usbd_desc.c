#include "usbd_core.h"
#include "usbd_desc.h"

#define USBD_VID 0x0483U
#define USBD_PID 0x5740U

static uint8_t DeviceDescriptor[18] = {
    0x12, 0x01, 0x00, 0x02, 0x02, 0x02, 0x01, 64,
    (uint8_t)(USBD_VID & 0xFF), (uint8_t)(USBD_VID >> 8),
    (uint8_t)(USBD_PID & 0xFF), (uint8_t)(USBD_PID >> 8),
    0x00, 0x02, 0x01, 0x02, 0x03, 0x01
};

static uint8_t LangIDDesc[4] = {0x04, 0x03, 0x09, 0x04};

static uint8_t ManufacturerStr[] = {
    0x1A, 0x03,
    'T', 0, 'a', 0, 'c', 0, 't', 0, 'i', 0, 'c', 0, 'a', 0, 'l', 0, 'L', 0, 'i', 0, 'g', 0, 'h', 0, 't', 0
};

static uint8_t ProductStr[] = {
    0x30, 0x03,
    'T', 0, 'a', 0, 'c', 0, 't', 0, 'i', 0, 'c', 0, 'a', 0, 'l', 0, ' ', 0,
    'L', 0, 'i', 0, 'g', 0, 'h', 0, 't', 0, ' ', 0, 'C', 0, 'o', 0, 'n', 0,
    't', 0, 'r', 0, 'o', 0, 'l', 0, 'l', 0, 'e', 0, 'r', 0
};

static uint8_t SerialStr[] = {
    0x0A, 0x03, '0', 0, '0', 0, '0', 0, '1', 0
};

static uint8_t ConfigStr[] = {
    0x14, 0x03,
    'C', 0, 'D', 0, 'C', 0, ' ', 0, 'C', 0, 'o', 0, 'n', 0, 'f', 0, 'i', 0, 'g', 0
};

static uint8_t InterfaceStr[] = {
    0x1A, 0x03,
    'C', 0, 'D', 0, 'C', 0, ' ', 0, 'I', 0, 'n', 0, 't', 0, 'e', 0, 'r', 0, 'f', 0, 'a', 0, 'c', 0, 'e', 0
};

uint8_t *USBD_CDC_DeviceDescriptor(USBD_SpeedTypeDef speed, uint16_t *length)
{
    (void)speed;
    *length = sizeof(DeviceDescriptor);
    return DeviceDescriptor;
}

uint8_t *USBD_CDC_LangIDStrDescriptor(USBD_SpeedTypeDef speed, uint16_t *length)
{
    (void)speed;
    *length = sizeof(LangIDDesc);
    return LangIDDesc;
}

uint8_t *USBD_CDC_ManufacturerStrDescriptor(USBD_SpeedTypeDef speed, uint16_t *length)
{
    (void)speed;
    *length = sizeof(ManufacturerStr);
    return ManufacturerStr;
}

uint8_t *USBD_CDC_ProductStrDescriptor(USBD_SpeedTypeDef speed, uint16_t *length)
{
    (void)speed;
    *length = sizeof(ProductStr);
    return ProductStr;
}

uint8_t *USBD_CDC_SerialStrDescriptor(USBD_SpeedTypeDef speed, uint16_t *length)
{
    (void)speed;
    *length = sizeof(SerialStr);
    return SerialStr;
}

uint8_t *USBD_CDC_ConfigStrDescriptor(USBD_SpeedTypeDef speed, uint16_t *length)
{
    (void)speed;
    *length = sizeof(ConfigStr);
    return ConfigStr;
}

uint8_t *USBD_CDC_InterfaceStrDescriptor(USBD_SpeedTypeDef speed, uint16_t *length)
{
    (void)speed;
    *length = sizeof(InterfaceStr);
    return InterfaceStr;
}

USBD_DescriptorsTypeDef FS_Desc = {
    USBD_CDC_DeviceDescriptor,
    USBD_CDC_LangIDStrDescriptor,
    USBD_CDC_ManufacturerStrDescriptor,
    USBD_CDC_ProductStrDescriptor,
    USBD_CDC_SerialStrDescriptor,
    USBD_CDC_ConfigStrDescriptor,
    USBD_CDC_InterfaceStrDescriptor,
};
