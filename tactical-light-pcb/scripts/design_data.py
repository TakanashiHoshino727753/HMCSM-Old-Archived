#!/usr/bin/env python3
"""Single source of truth for the tactical light PCB design.

Board: 40 x 62 mm, 6 layers, STM32G0B1RBT6, USB-C PD sink (UCPD1),
BQ25798 2S charger, LM3409 3 A LED driver, 5 mW 520 nm laser switch,
2S pack protection (HY2120 + 8205A) and MCU cell balancing.
"""

from __future__ import annotations

import re
from collections import OrderedDict

BOARD_W = 40.0
BOARD_H = 62.0
BOARD_LAYERS = 6

# ---------------------------------------------------------------------------
# Pin-name tables (used to draw the simplified schematic symbols)
# ---------------------------------------------------------------------------

MCU_PIN_NAMES = {
    1: "PC11", 2: "PC12", 3: "PC13", 4: "PC14", 5: "PC15", 6: "VBAT",
    7: "VREF+", 8: "VDD", 9: "VSS", 10: "PF0", 11: "PF1", 12: "PF2-NRST",
    13: "PC0", 14: "PC1", 15: "PC2", 16: "PC3", 17: "PA0", 18: "PA1",
    19: "PA2", 20: "PA3", 21: "PA4", 22: "PA5", 23: "PA6", 24: "PA7",
    25: "PC4", 26: "PC5", 27: "PB0", 28: "PB1", 29: "PB2", 30: "PB10",
    31: "PB11", 32: "PB12", 33: "PB13", 34: "PB14", 35: "PB15", 36: "PA8",
    37: "PA9/DBCC1", 38: "PC6", 39: "PC7", 40: "PD8", 41: "PD9",
    42: "PA10/DBCC2", 43: "PA11/USB_DM", 44: "PA12/USB_DP", 45: "PA13/SWDIO",
    46: "PA14/BOOT0/SWCLK", 47: "PA15", 48: "PC8", 49: "PC9", 50: "PD0",
    51: "PD1", 52: "PD2", 53: "PD3", 54: "PD4", 55: "PD5", 56: "PD6",
    57: "PB3", 58: "PB4", 59: "PB5", 60: "PB6", 61: "PB7", 62: "PB8",
    63: "PB9", 64: "PC10",
}

BQ_PIN_NAMES = {
    1: "STAT", 2: "VBUS", 3: "VBUS", 4: "BTST1", 5: "REGN", 6: "D+",
    7: "D-", 8: "VAC2", 9: "VAC1", 10: "ACDRV2", 11: "ACDRV1", 12: "QON",
    13: "CE", 14: "SCL", 15: "SDA", 16: "TS", 17: "ILIM_HIZ", 18: "BATP",
    19: "BTST2", 20: "PROG", 21: "INT", 22: "BAT", 23: "BAT", 24: "SDRV",
    25: "SYS", 26: "SW2", 27: "GND", 28: "SW1", 29: "PMID",
}

LM3409_PIN_NAMES = {
    1: "UVLO", 2: "IADJ", 3: "EN", 4: "COFF", 5: "GND", 6: "PGATE",
    7: "CSN", 8: "CSP", 9: "VCC", 10: "VIN", 11: "EP",
}

TPS_PIN_NAMES = {1: "GND", 2: "SW", 3: "VIN", 4: "VFB", 5: "EN", 6: "VBST"}
HY2120_PIN_NAMES = {1: "OD", 2: "OC", 3: "CS", 4: "VC", 5: "VDD", 6: "VSS"}
FET8205_PIN_NAMES = {1: "D1", 2: "S1", 3: "S1", 4: "G1", 5: "G2", 6: "S2", 7: "S2", 8: "D2"}
USBLC6_PIN_NAMES = {1: "I/O1", 2: "GND", 3: "I/O2", 4: "I/O2", 5: "VBUS", 6: "I/O1"}
TCPP01_PIN_NAMES = {1: "CC2", 2: "GND", 3: "CC1", 4: "SOURCE", 5: "GATE", 6: "VBUS_CTRL",
                    7: "CC1c", 8: "IN_GD", 9: "CC2c", 10: "DB/", 11: "FLT/", 12: "VCC", 13: "EP"}
PMOS_PIN_NAMES = {1: "G", 2: "S", 3: "D"}
AOD4185_PIN_NAMES = {1: "G", 2: "D", 3: "S"}
DIODE_PIN_NAMES = {1: "K", 2: "A"}
PASSIVE_PIN_NAMES = {1: "1", 2: "2"}
LED_PIN_NAMES = {1: "A", 2: "K"}

# ---------------------------------------------------------------------------
# Component list
# ---------------------------------------------------------------------------

COMPONENTS = []
_auto = {"R": 0, "C": 0}


def add(ref, value, footprint, pins, pin_names=None, mpn="", lcsc="", note="",
        power=False, kind="part"):
    """Add one component.

    pins: dict pin_number -> net name (or None for no-connect).
    """
    if ref is None:
        raise ValueError("explicit ref required")
    COMPONENTS.append({
        "ref": ref,
        "value": value,
        "footprint": footprint,
        "pins": OrderedDict((str(k), v) for k, v in pins.items()),
        "pin_names": pin_names or {},
        "mpn": mpn,
        "lcsc": lcsc,
        "note": note,
        "power": power,
        "kind": kind,
    })


def add_r(value, p1, p2, footprint="Resistor_SMD:R_0603_1608Metric", mpn="", lcsc="", note=""):
    _auto["R"] += 1
    ref = f"R{_auto['R']}"
    add(ref, value, footprint, {1: p1, 2: p2}, PASSIVE_PIN_NAMES, mpn, lcsc, note, kind="resistor")
    return ref


def add_c(value, p1, p2, footprint="Capacitor_SMD:C_0603_1608Metric", mpn="", lcsc="", note=""):
    _auto["C"] += 1
    ref = f"C{_auto['C']}"
    add(ref, value, footprint, {1: p1, 2: p2}, PASSIVE_PIN_NAMES, mpn, lcsc, note, kind="capacitor")
    return ref


# --- MCU -------------------------------------------------------------------
add("U1", "STM32G0B1RBT6", "Package_QFP:LQFP-64_10x10mm_P0.5mm", {
    1: None, 2: None, 3: None, 4: None, 5: None, 6: "3V3", 7: "3V3", 8: "3V3", 9: "GND",
    10: None, 11: None, 12: "NRST", 13: None, 14: None, 15: None, 16: None,
    17: "LED_PWM", 18: "ADC_CELL1", 19: "ADC_TOTAL", 20: "NTC_SENSE",
    21: "LED_RED", 22: "LED_YEL", 23: "LED_GRN1", 24: "LED_GRN2",
    25: None, 26: None, 27: "KEY", 28: "CHG_INT", 29: "CHG_CE",
    30: "BAL1_EN", 31: "BAL2_EN", 32: "CHG_QON", 33: "TCPP_DB", 34: "TCPP_FLT",
    35: "CC2", 36: "CC1", 37: None, 38: None, 39: None, 40: None, 41: None,
    42: None, 43: "USB_DM", 44: "USB_DP", 45: "SWDIO", 46: "SWCLK",
    47: None, 48: None, 49: None, 50: None, 51: None, 52: None, 53: None,
    54: None, 55: None, 56: None, 57: None, 58: None, 59: None,
    60: "CHG_SCL", 61: "CHG_SDA", 62: "CHG_STAT", 63: "LASER_EN", 64: None,
}, MCU_PIN_NAMES, mpn="STM32G0B1RBT6", note="LQFP64, USB_DRD_FS + UCPD1")

# --- BQ25798 ---------------------------------------------------------------
add("U2", "BQ25798RQMR", "Package_DFN_QFN:Texas_RQM0029A_VQFN-29_4x4mm_P0.4mm", {
    1: "CHG_STAT", 2: "VBUS", 3: "VBUS", 4: "BQ_BTST1", 5: "BQ_REGN",
    6: None, 7: None, 8: "VBUS", 9: "VBUS", 10: "GND", 11: "GND", 12: "CHG_QON",
    13: "CHG_CE", 14: "CHG_SCL", 15: "CHG_SDA", 16: "BQ_TS", 17: "BQ_REGN",
    18: "BQ_BATP", 19: "BQ_BTST2", 20: "BQ_PROG", 21: "CHG_INT", 22: "BAT_P",
    23: "BAT_P", 24: "BQ_SDRV", 25: "SYS", 26: "BQ_SW2", 27: "GND",
    28: "BQ_SW1", 29: "BQ_PMID",
}, BQ_PIN_NAMES, mpn="BQ25798RQMR", note="4A buck-boost 2S charger, I2C")

# --- LM3409 ----------------------------------------------------------------
add("U3", "LM3409HVMYX", "Package_SO:MSOP-10-1EP_3x3mm_P0.5mm_EP1.68x1.88mm", {
    1: "LM_UVLO", 2: "LM_IADJ", 3: "LED_PWM", 4: "LM_COFF", 5: "GND",
    6: "LED_PGATE", 7: "Q1_SRC", 8: "SYS", 9: "LM_VCC", 10: "SYS", 11: "GND",
}, LM3409_PIN_NAMES, mpn="LM3409HVMYX", lcsc="C529298", note="P-FET buck LED controller")

# --- TPS562201 bucks -------------------------------------------------------
add("U4", "TPS562201DDCR", "Package_TO_SOT_SMD:SOT-23-6", {
    1: "GND", 2: "BUCK3_SW", 3: "SYS", 4: "BUCK3_FB", 5: "BUCK3_EN", 6: "BUCK3_BST",
}, TPS_PIN_NAMES, mpn="TPS562201DDCR", lcsc="C90061", note="3.3 V 2 A buck")
add("U5", "TPS562201DDCR", "Package_TO_SOT_SMD:SOT-23-6", {
    1: "GND", 2: "BUCK5_SW", 3: "SYS", 4: "BUCK5_FB", 5: "BUCK5_EN", 6: "BUCK5_BST",
}, TPS_PIN_NAMES, mpn="TPS562201DDCR", lcsc="C90061", note="5 V 2 A buck")

# --- 2S protection ---------------------------------------------------------
add("U6", "HY2120-CB", "Package_TO_SOT_SMD:SOT-23-6", {
    1: "PROT_OD", 2: "PROT_OC", 3: "PROT_CS", 4: "PROT_VC", 5: "PROT_VDD", 6: "B_NEG",
}, HY2120_PIN_NAMES, mpn="HY2120-CB", lcsc="C116509", note="2S overcharge/overdischarge/overcurrent")
add("U7", "8205A", "Package_SO:TSSOP-8_4.4x3mm_P0.65mm", {
    1: "PROT_DRAIN", 2: "B_NEG", 3: "B_NEG", 4: "PROT_OD", 5: "PROT_OC",
    6: "GND", 7: "GND", 8: "PROT_DRAIN",
}, FET8205_PIN_NAMES, mpn="8205A", lcsc="C181100", note="Dual N-MOS low-side protection switch")

# --- USB ESD ---------------------------------------------------------------
add("U8", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", {
    1: "USB_DP_CONN", 2: "GND", 3: "USB_DM_CONN", 4: "USB_DM", 5: "VBUS", 6: "USB_DP",
}, USBLC6_PIN_NAMES, mpn="USBLC6-2SC6", note="USB D+/D- ESD protection")

# --- USB-C CC/VBUS OVP protection -----------------------------------------
add("U9", "TCPP01-M12", "Package_DFN_QFN:QFN-12-1EP_3x3mm_P0.5mm_EP1.45x1.45mm", {
    1: "CC2", 2: "GND", 3: "CC1", 4: "VBUS", 5: "TCPP_GATE", 6: "TCPP_VBUS_CTRL",
    7: "CC1_CONN", 8: "VBUS_CONN", 9: "CC2_CONN", 10: "TCPP_DB", 11: "TCPP_FLT",
    12: "3V3", 13: "GND",
}, TCPP01_PIN_NAMES, mpn="TCPP01-M12", note="USB-C CC OVP + VBUS OVP/ESD, external N-MOS gate driver")
add("T1", "AO3400A", "Package_TO_SOT_SMD:SOT-23", {
    1: "TCPP_GATE", 2: "VBUS", 3: "VBUS_CONN",
}, PMOS_PIN_NAMES, mpn="AO3400A", note="USB-C VBUS N-MOSFET (drain=connector, source=system)")

# --- Power switches --------------------------------------------------------
add("Q1", "AOD4185", "Package_TO_SOT_SMD:TO-252-2", {
    1: "LED_PGATE", 2: "LED_SW", 3: "Q1_SRC",
}, AOD4185_PIN_NAMES, mpn="AOD4185", note="P-MOS high-side LED buck switch, -40V/-30A")
add("Q2", "AO3401", "Package_TO_SOT_SMD:SOT-23", {
    1: "LASER_PGATE", 2: "LASER_VCC", 3: "LASER_OUT",
}, PMOS_PIN_NAMES, mpn="AO3401", note="Laser high-side load switch")
add("Q3", "2N7002", "Package_TO_SOT_SMD:SOT-23", {
    1: "LASER_EN", 2: "GND", 3: "LASER_PGATE",
}, PMOS_PIN_NAMES, mpn="2N7002", note="Laser P-MOS gate driver")
add("Q4", "AO3401", "Package_TO_SOT_SMD:SOT-23", {
    1: "BAL1_G", 2: "BM", 3: "BAL1_D",
}, PMOS_PIN_NAMES, mpn="AO3401", note="Cell 1 balance P-MOS")
add("Q5", "2N7002", "Package_TO_SOT_SMD:SOT-23", {
    1: "BAL1_EN", 2: "GND", 3: "BAL1_G",
}, PMOS_PIN_NAMES, mpn="2N7002", note="Cell 1 balance N-MOS level shift")
add("Q6", "AO3401", "Package_TO_SOT_SMD:SOT-23", {
    1: "BAL2_G", 2: "BAT_P", 3: "BAL2_D",
}, PMOS_PIN_NAMES, mpn="AO3401", note="Cell 2 balance P-MOS")
add("Q7", "2N7002", "Package_TO_SOT_SMD:SOT-23", {
    1: "BAL2_EN", 2: "GND", 3: "BAL2_G",
}, PMOS_PIN_NAMES, mpn="2N7002", note="Cell 2 balance N-MOS level shift")

# --- Diodes ----------------------------------------------------------------
add("D1", "SS54", "Diode_SMD:D_SMC", {1: "LED_SW", 2: "GND"}, DIODE_PIN_NAMES,
    mpn="SS54", note="5 A 40 V Schottky freewheel diode")
add("D2", "SMBJ12A", "Diode_SMD:D_SMB", {1: "VBUS_CONN", 2: "GND"}, DIODE_PIN_NAMES,
    mpn="SMBJ12A", note="VBUS TVS, 12 V standoff")

# --- Inductors -------------------------------------------------------------
add("L1", "4.7uH", "Inductor_SMD:L_Bourns_SRN6045TA", {1: "BUCK3_SW", 2: "3V3"},
    PASSIVE_PIN_NAMES, mpn="SRN6045TA-4R7M", note="3.3 V buck inductor, >=4 A")
add("L2", "4.7uH", "Inductor_SMD:L_Bourns_SRN6045TA", {1: "BUCK5_SW", 2: "5V"},
    PASSIVE_PIN_NAMES, mpn="SRN6045TA-4R7M", note="5 V buck inductor, >=4 A")
add("L3", "10uH", "Inductor_SMD:L_12x12mm_H6mm", {1: "LED_SW", 2: "LED_PLUS"},
    PASSIVE_PIN_NAMES, mpn="12x12mm 10uH >=6A", note="LED buck inductor")
add("L4", "2.2uH", "Inductor_SMD:L_Bourns_SRN8040TA", {1: "BQ_SW1", 2: "BQ_SW2"},
    PASSIVE_PIN_NAMES, mpn="SRN8040TA-2R2M", note="BQ25798 buck-boost inductor, >=6 A")

# --- User LEDs -------------------------------------------------------------
add("LED1", "Red", "LED_SMD:LED_0603_1608Metric", {1: "LED1_A", 2: "GND"}, LED_PIN_NAMES, note="Battery low")
add("LED2", "Yellow", "LED_SMD:LED_0603_1608Metric", {1: "LED2_A", 2: "GND"}, LED_PIN_NAMES, note="Battery mid")
add("LED3", "Green", "LED_SMD:LED_0603_1608Metric", {1: "LED3_A", 2: "GND"}, LED_PIN_NAMES, note="Battery good")
add("LED4", "Green", "LED_SMD:LED_0603_1608Metric", {1: "LED4_A", 2: "GND"}, LED_PIN_NAMES, note="Battery full")

# --- Connectors ------------------------------------------------------------
add("J1", "LED 4P", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", {
    1: "LED_PLUS", 2: "GND", 3: "NTC_SENSE", 4: "GND",
}, {1: "LED+", 2: "LED-", 3: "NTC", 4: "NTC_GND"}, note="LED head: LED+/LED-/NTC/NTC-GND")
add("J2", "BAT 3P", "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", {
    1: "BAT_P", 2: "BM", 3: "B_NEG",
}, {1: "B+", 2: "BM", 3: "B-"}, note="2S pack: B+/BM/B-")
add("J3", "LASER 3P", "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", {
    1: "LASER_OUT", 2: "GND", 3: "LASER_EN",
}, {1: "VCC", 2: "GND", 3: "EN/TTL"}, note="Laser module, 2-wire or 3-wire")
add("J4", "USB-C 16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", {
    "A1": "GND", "A4": "VBUS_CONN", "A5": "CC1_CONN", "A6": "USB_DP_CONN", "A7": "USB_DM_CONN",
    "A8": None, "A9": "VBUS_CONN", "A12": "GND", "B1": "GND", "B4": "VBUS_CONN",
    "B5": "CC2_CONN", "B6": "USB_DP_CONN", "B7": "USB_DM_CONN", "B8": None,
    "B9": "VBUS_CONN", "B12": "GND", "S1": "CHASSIS",
}, {k: k for k in ["A1","A4","A5","A6","A7","A8","A9","A12","B1","B4","B5","B6","B7","B8","B9","B12","S1"]},
    mpn="TYPE-C-31-M-12", lcsc="C165948", note="USB-C receptacle, USB2.0 + PD")
add("J5", "SWD 2x3", "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical", {
    1: "3V3", 2: "SWDIO", 3: "SWCLK", 4: "NRST", 5: "GND", 6: "GND",
}, {1: "3V3", 2: "SWDIO", 3: "SWCLK", 4: "NRST", 5: "GND", 6: "GND"}, note="SWD + NRST")
add("J6", "KEY 2.5mm", "tactical:Jack_2.5mm_Mono_THT", {1: "KEY", 2: "GND"},
    {1: "TIP", 2: "SLEEVE"}, note="2.5 mm mono remote switch jack")
add("JP1", "LASER VCC", "Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm", {
    1: "5V", 2: "LASER_VCC", 3: "3V3",
}, {1: "5V", 2: "VCC", 3: "3V3"}, note="Laser supply select, default 5 V (1-2)")
add("JP2", "BOOT0", "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", {
    1: "3V3", 2: "SWCLK",
}, {1: "3V3", 2: "BOOT0/SWCLK"}, note="Close to force ROM DFU at reset")

# --- Mounting holes --------------------------------------------------------
for i in range(1, 5):
    add(f"H{i}", "M2", "MountingHole:MountingHole_2.2mm_M2_Pad", {1: "CHASSIS"},
        {1: "CHASSIS"}, note="Chassis mounting hole, isolated from GND by 1M//1nF")

# ---------------------------------------------------------------------------
# BQ25798 charger passives
# ---------------------------------------------------------------------------
add_r("100R", "BQ_BATP", "BAT_P", mpn="100R 1%", note="BATP series resistor")
add_r("8.2k", "BQ_PROG", "GND", mpn="8.2k 1%", note="PROG: 2S, 750 kHz")
add_r("10k", "BQ_REGN", "BQ_TS", mpn="10k 1%", note="TS divider top (fixed 25 C)")
add_r("10k", "BQ_TS", "GND", mpn="10k 1%", note="TS divider bottom")
add_r("10k", "3V3", "CHG_SCL", mpn="10k", note="I2C pull-up")
add_r("10k", "3V3", "CHG_SDA", mpn="10k", note="I2C pull-up")
add_r("10k", "3V3", "CHG_INT", mpn="10k", note="INT pull-up")
add_r("10k", "3V3", "CHG_STAT", mpn="10k", note="STAT pull-up")
add_r("100k", "3V3", "CHG_CE", mpn="100k", note="CE pull-up, default charge off")

add_c("10uF/25V", "VBUS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="VBUS input cap")
add_c("10uF/25V", "VBUS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="VBUS input cap")
add_c("100nF", "VBUS", "GND", note="VBUS HF decoupling")
add_c("10uF/25V", "BQ_PMID", "GND", "Capacitor_SMD:C_0805_2012Metric", note="PMID cap")
add_c("10uF/25V", "BQ_PMID", "GND", "Capacitor_SMD:C_0805_2012Metric", note="PMID cap")
add_c("100nF", "BQ_PMID", "GND", note="PMID HF decoupling")
for _ in range(4):
    add_c("10uF/25V", "SYS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="SYS bulk cap")
add_c("100nF", "SYS", "GND", note="SYS HF decoupling")
add_c("10uF/25V", "BAT_P", "GND", "Capacitor_SMD:C_0805_2012Metric", note="BAT cap")
add_c("10uF/25V", "BAT_P", "GND", "Capacitor_SMD:C_0805_2012Metric", note="BAT cap")
add_c("4.7uF/10V", "BQ_REGN", "GND", "Capacitor_SMD:C_0805_2012Metric", note="REGN LDO cap")
add_c("47nF", "BQ_BTST1", "BQ_SW1", note="BTST1 bootstrap")
add_c("47nF", "BQ_BTST2", "BQ_SW2", note="BTST2 bootstrap")
add_c("1nF", "BQ_SDRV", "GND", note="SDRV cap (no ship FET)")
add_c("100nF", "BQ_TS", "GND", note="TS filter")

# ---------------------------------------------------------------------------
# 3.3 V buck
# ---------------------------------------------------------------------------
add_c("10uF/25V", "SYS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="3V3 buck input")
add_c("100nF", "SYS", "GND", note="3V3 buck input HF")
add_c("100nF", "BUCK3_BST", "BUCK3_SW", note="3V3 buck bootstrap")
add_c("22uF/10V", "3V3", "GND", "Capacitor_SMD:C_1206_3216Metric", note="3V3 output")
add_c("22uF/10V", "3V3", "GND", "Capacitor_SMD:C_1206_3216Metric", note="3V3 output")
add_c("100nF", "3V3", "GND", note="3V3 output HF")
add_r("100k", "SYS", "BUCK3_EN", mpn="100k", note="3V3 EN divider top")
add_r("100k", "BUCK3_EN", "GND", mpn="100k", note="3V3 EN divider bottom")
add_r("100k", "3V3", "BUCK3_FB", mpn="100k 1%", note="3V3 FB top")
add_r("30.1k", "BUCK3_FB", "GND", mpn="30.1k 1%", note="3V3 FB bottom")
add_c("22pF", "3V3", "BUCK3_FB", note="3V3 feed-forward")

# ---------------------------------------------------------------------------
# 5 V buck
# ---------------------------------------------------------------------------
add_c("10uF/25V", "SYS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="5V buck input")
add_c("100nF", "SYS", "GND", note="5V buck input HF")
add_c("100nF", "BUCK5_BST", "BUCK5_SW", note="5V buck bootstrap")
add_c("22uF/10V", "5V", "GND", "Capacitor_SMD:C_1206_3216Metric", note="5V output")
add_c("22uF/10V", "5V", "GND", "Capacitor_SMD:C_1206_3216Metric", note="5V output")
add_c("100nF", "5V", "GND", note="5V output HF")
add_r("100k", "SYS", "BUCK5_EN", mpn="100k", note="5V EN divider top")
add_r("100k", "BUCK5_EN", "GND", mpn="100k", note="5V EN divider bottom")
add_r("100k", "5V", "BUCK5_FB", mpn="100k 1%", note="5V FB top")
add_r("18.2k", "BUCK5_FB", "GND", mpn="18.2k 1%", note="5V FB bottom")
add_c("22pF", "5V", "BUCK5_FB", note="5V feed-forward")

# ---------------------------------------------------------------------------
# LM3409 LED driver
# ---------------------------------------------------------------------------
add_c("10uF/25V", "SYS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="LED driver input")
add_c("10uF/25V", "SYS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="LED driver input")
add_c("100nF", "SYS", "GND", note="LED driver input HF")
add_c("1uF", "LM_VCC", "SYS", note="LM3409 VCC cap (VIN referenced)")
add_c("22pF", "LM_COFF", "GND", note="LM3409 COFF")
add_c("2.2uF/16V", "LED_PLUS", "GND", "Capacitor_SMD:C_0805_2012Metric", note="LED output cap")
add_r("100k", "SYS", "LM_UVLO", mpn="100k", note="UVLO divider top")
add_r("27k", "LM_UVLO", "GND", mpn="27k", note="UVLO divider bottom")
add_r("100k", "LM_IADJ", "GND", mpn="100k", note="IADJ -> 100 mV sense threshold")
add_r("100k", "LED_PWM", "GND", mpn="100k", note="LED EN pull-down, default off")
add_r("100k", "LED_PLUS", "LM_COFF", mpn="100k", note="ROFF from VO")
for _ in range(3):
    add_r("0.1R", "SYS", "Q1_SRC", "Resistor_SMD:R_1206_3216Metric", mpn="0.1R 1% 1206",
          note="Current sense 0.1R, three in parallel = 33.3 mOhm")
add_r("100k", "LED_PGATE", "Q1_SRC", mpn="100k", note="PFET gate-source pull-up")

# ---------------------------------------------------------------------------
# Laser switch
# ---------------------------------------------------------------------------
add_c("100nF", "LASER_VCC", "GND", note="Laser supply decoupling")
add_r("100k", "LASER_PGATE", "LASER_VCC", mpn="100k", note="Laser PFET gate pull-up")
add_r("100k", "LASER_EN", "GND", mpn="100k", note="Laser enable pull-down")

# ---------------------------------------------------------------------------
# 2S protection and balancing
# ---------------------------------------------------------------------------
add_r("330R", "BAT_P", "PROT_VDD", mpn="330R", note="HY2120 VDD filter")
add_r("330R", "BM", "PROT_VC", mpn="330R", note="HY2120 VC filter")
add_r("2k", "PROT_CS", "GND", mpn="2k", note="HY2120 CS sense resistor")
add_c("100nF", "PROT_VDD", "B_NEG", note="HY2120 VDD decoupling")
add_c("100nF", "PROT_VC", "B_NEG", note="HY2120 VC decoupling")
add_r("100R", "BAL1_D", "B_NEG", "Resistor_SMD:R_1206_3216Metric", mpn="100R 1% 1206",
      note="Cell 1 balance bleed")
add_r("100R", "BAL2_D", "BM", "Resistor_SMD:R_1206_3216Metric", mpn="100R 1% 1206",
      note="Cell 2 balance bleed")
add_r("100k", "BAL1_G", "BM", mpn="100k", note="Cell 1 PFET gate pull-up")
add_r("100k", "BAL2_G", "BAT_P", mpn="100k", note="Cell 2 PFET gate pull-up")
add_r("100k", "BAL1_EN", "GND", mpn="100k", note="Cell 1 balance pull-down")
add_r("100k", "BAL2_EN", "GND", mpn="100k", note="Cell 2 balance pull-down")

# ---------------------------------------------------------------------------
# Battery / NTC sensing
# ---------------------------------------------------------------------------
add_r("100k", "BAT_P", "ADC_TOTAL", mpn="100k 1%", note="Total pack voltage divider top")
add_r("33k", "ADC_TOTAL", "GND", mpn="33k 1%", note="Total pack voltage divider bottom")
add_c("100nF", "ADC_TOTAL", "GND", note="ADC filter")
add_r("100k", "BM", "ADC_CELL1", mpn="100k 1%", note="Cell 1 voltage divider top")
add_r("33k", "ADC_CELL1", "GND", mpn="33k 1%", note="Cell 1 voltage divider bottom")
add_c("100nF", "ADC_CELL1", "GND", note="ADC filter")
add_r("10k", "3V3", "NTC_SENSE", mpn="10k 1%", note="NTC pull-up")
add_c("100nF", "NTC_SENSE", "GND", note="NTC filter")

# ---------------------------------------------------------------------------
# User LEDs and key
# ---------------------------------------------------------------------------
add_r("1k", "LED_RED", "LED1_A", mpn="1k", note="Red LED current limit")
add_r("1k", "LED_YEL", "LED2_A", mpn="1k", note="Yellow LED current limit")
add_r("1k", "LED_GRN1", "LED3_A", mpn="1k", note="Green LED current limit")
add_r("1k", "LED_GRN2", "LED4_A", mpn="1k", note="Green LED current limit")
add_r("10k", "3V3", "KEY", mpn="10k", note="Key pull-up")
add_c("100nF", "KEY", "GND", note="Key debounce/filter")

# ---------------------------------------------------------------------------
# MCU support
# ---------------------------------------------------------------------------
add_r("10k", "3V3", "NRST", mpn="10k", note="NRST pull-up")
add_c("100nF", "NRST", "GND", note="NRST filter")
add_r("10k", "SWCLK", "GND", mpn="10k", note="BOOT0/SWCLK pull-down")
add_c("4.7uF/10V", "3V3", "GND", "Capacitor_SMD:C_0805_2012Metric", note="MCU VDD bulk")
add_c("100nF", "3V3", "GND", note="MCU VDD decoupling")
add_c("100nF", "3V3", "GND", note="VREF+ decoupling")
add_c("100nF", "3V3", "GND", note="VBAT decoupling")
add_c("100nF", "3V3", "GND", note="MCU spare decoupling")

# ---------------------------------------------------------------------------
# USB-C TCPP01-M12 protection passives
# ---------------------------------------------------------------------------
add_r("100k", "TCPP_GATE", "VBUS", mpn="100k", note="TCPP01 T1 gate-source pull-down")
add_r("10k", "VBUS_CONN", "TCPP_VBUS_CTRL", mpn="10k 1%", note="TCPP01 VBUS OVP divider top")
add_r("1.15k", "TCPP_VBUS_CTRL", "GND", mpn="1.15k 1%", note="TCPP01 VBUS OVP divider bottom (12.1 V)")
add_r("10k", "3V3", "TCPP_FLT", mpn="10k", note="TCPP01 FLT pull-up")
add_c("100nF/50V", "VBUS_CONN", "GND", mpn="100nF 50V X7R", note="TCPP01 VBUS ESD capacitor")
add_c("1uF/25V", "VBUS_CONN", "GND", "Capacitor_SMD:C_0805_2012Metric", note="VBUS connector-side bulk")
add_c("220pF/25V", "CC1_CONN", "GND", mpn="220pF 25V", note="CC1 line capacitance")
add_c("220pF/25V", "CC2_CONN", "GND", mpn="220pF 25V", note="CC2 line capacitance")
add_c("1uF/10V", "3V3", "GND", "Capacitor_SMD:C_0805_2012Metric", note="TCPP01 VCC decoupling")
add_c("100nF", "3V3", "GND", note="TCPP01 VCC HF decoupling")

# ---------------------------------------------------------------------------
# Chassis isolation
# ---------------------------------------------------------------------------
add_r("1M", "CHASSIS", "GND", mpn="1M", note="Chassis bleed resistor")
add_c("1nF/50V", "CHASSIS", "GND", note="Chassis RF capacitor")

# ---------------------------------------------------------------------------
# Derived net map and validation
# ---------------------------------------------------------------------------

def build_nets():
    nets = OrderedDict()
    for comp in COMPONENTS:
        for pin, net in comp["pins"].items():
            if net:
                nets.setdefault(net, []).append((comp["ref"], pin))
    return nets


def validate():
    errors = []
    refs = [c["ref"] for c in COMPONENTS]
    if len(refs) != len(set(refs)):
        dup = sorted({r for r in refs if refs.count(r) > 1})
        errors.append(f"duplicate references: {dup}")
    nets = build_nets()
    # Every net must have at least two connections except dedicated test/antenna nets.
    for net, conns in nets.items():
        if len(conns) < 2:
            errors.append(f"net {net} has only one connection: {conns}")
    # Check each pin number appears at most once in a component's net map
    for comp in COMPONENTS:
        if len(comp["pins"]) != len(set(comp["pins"])):
            errors.append(f"{comp['ref']}: duplicate pin numbers")
    # Known power nets must exist
    for required in ("GND", "3V3", "5V", "SYS", "VBUS", "BAT_P", "BM", "B_NEG"):
        if required not in nets:
            errors.append(f"missing required net {required}")
    return errors, nets


if __name__ == "__main__":
    errs, nets = validate()
    print(f"components: {len(COMPONENTS)}")
    print(f"nets: {len(nets)}")
    print(f"pins: {sum(len(c['pins']) for c in COMPONENTS)}")
    if errs:
        print("VALIDATION ERRORS:")
        for e in errs:
            print(" -", e)
        raise SystemExit(1)
    print("validation OK")
