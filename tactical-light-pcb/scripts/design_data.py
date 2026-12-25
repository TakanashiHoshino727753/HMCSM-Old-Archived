#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Single source of truth for the tactical light PCB design.

Components, pins, nets and (approximate) PCB placement.  The schematic
generator, BOM generator and PCB generator all consume this module.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Symbol pin definitions (number, name).  Pin numbers MUST match footprint
# pad numbers.
# ---------------------------------------------------------------------------
PIN_DEFS = {
    "R": [("1", "1"), ("2", "2")],
    "C": [("1", "1"), ("2", "2")],
    "L": [("1", "1"), ("2", "2")],
    "FUSE": [("1", "1"), ("2", "2")],
    "NTC": [("1", "1"), ("2", "2")],
    "D": [("1", "K"), ("2", "A")],
    "LED": [("1", "K"), ("2", "A")],
    "Q_NMOS": [("1", "G"), ("2", "S"), ("3", "D")],
    "Q_PMOS": [("1", "G"), ("2", "S"), ("3", "D")],
    "Q_DUAL_NMOS": [
        ("1", "D"), ("2", "S1"), ("3", "S1"), ("4", "G1"),
        ("5", "G2"), ("6", "S2"), ("7", "S2"), ("8", "D2"),
    ],
    "Q_PMOS_SO8": [
        ("1", "S"), ("2", "S"), ("3", "S"), ("4", "G"),
        ("5", "D"), ("6", "D"), ("7", "D"), ("8", "D"),
    ],
    "BUTTON": [("1", "1"), ("2", "2")],
    "TESTPOINT": [("1", "1")],
    "MOUNTING": [("1", "1")],
    "JUMPER3": [("1", "1"), ("2", "2"), ("3", "3")],
    "CONN3": [("1", "1"), ("2", "2"), ("3", "3")],
    "CONN4": [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")],
    "CONN5": [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"), ("5", "5")],
    "JACK25": [("1", "TIP"), ("2", "SLEEVE"), ("3", "SHUNT")],
    "USB_C": [
        ("A1", "GND"), ("A4", "VBUS"), ("A5", "CC1"), ("A6", "D+"),
        ("A7", "D-"), ("A8", "SBU1"), ("A9", "VBUS"), ("A12", "GND"),
        ("B1", "GND"), ("B4", "VBUS"), ("B5", "CC2"), ("B6", "D+"),
        ("B7", "D-"), ("B8", "SBU2"), ("B9", "VBUS"), ("B12", "GND"),
        ("S1", "SHIELD"),
    ],
    "USBLC6": [
        ("1", "IO1_C"), ("2", "GND"), ("3", "IO2_C"),
        ("4", "IO2_M"), ("5", "VBUS"), ("6", "IO1_M"),
    ],
    "CH340N": [
        ("1", "UD+"), ("2", "UD-"), ("3", "GND"), ("4", "RTS#"),
        ("5", "VCC"), ("6", "TXD"), ("7", "RXD"), ("8", "V3"),
    ],
    "HY2120": [
        ("1", "OD"), ("2", "OC"), ("3", "CS"),
        ("4", "VC"), ("5", "VDD"), ("6", "VSS"),
    ],
    "TPS562201": [
        ("1", "GND"), ("2", "SW"), ("3", "VIN"),
        ("4", "VFB"), ("5", "EN"), ("6", "VBST"),
    ],
    "LM3409": [
        ("1", "UVLO"), ("2", "IADJ"), ("3", "EN"), ("4", "COFF"),
        ("5", "GND"), ("6", "PGATE"), ("7", "CSN"), ("8", "CSP"),
        ("9", "VCC"), ("10", "VIN"), ("11", "EP"),
    ],
    "BQ25798": [
        ("1", "STAT"), ("2", "VBUS"), ("3", "VBUS"), ("4", "BTST1"),
        ("5", "REGN"), ("6", "D+"), ("7", "D-"), ("8", "VAC2"),
        ("9", "VAC1"), ("10", "ACDRV2"), ("11", "ACDRV1"), ("12", "QON"),
        ("13", "CE"), ("14", "SCL"), ("15", "SDA"), ("16", "TS"),
        ("17", "ILIM_HIZ"), ("18", "BATP"), ("19", "BTST2"), ("20", "PROG"),
        ("21", "INT"), ("22", "BAT"), ("23", "BAT"), ("24", "SDRV"),
        ("25", "SYS"), ("26", "SW2"), ("27", "GND"), ("28", "SW1"),
        ("29", "PMID"),
    ],
    "STM32G071RBT6": [
        ("1", "PC11"), ("2", "PC12"), ("3", "PC13"), ("4", "PC14-OSC32_IN"),
        ("5", "PC15-OSC32_OUT"), ("6", "VBAT"), ("7", "VREF+"), ("8", "VDD/VDDA"),
        ("9", "VSS/VSSA"), ("10", "PF0-OSC_IN"), ("11", "PF1-OSC_OUT"), ("12", "PF2-NRST"),
        ("13", "PC0"), ("14", "PC1"), ("15", "PC2"), ("16", "PC3"),
        ("17", "PA0"), ("18", "PA1"), ("19", "PA2"), ("20", "PA3"),
        ("21", "PA4"), ("22", "PA5"), ("23", "PA6"), ("24", "PA7"),
        ("25", "PC4"), ("26", "PC5"), ("27", "PB0"), ("28", "PB1"),
        ("29", "PB2"), ("30", "PB10"), ("31", "PB11"), ("32", "PB12"),
        ("33", "PB13"), ("34", "PB14"), ("35", "PB15"), ("36", "PA8"),
        ("37", "PA9"), ("38", "PC6"), ("39", "PC7"), ("40", "PD8"),
        ("41", "PD9"), ("42", "PA10"), ("43", "PA11[PA9]"), ("44", "PA12[PA10]"),
        ("45", "PA13"), ("46", "PA14-BOOT0"), ("47", "PA15"), ("48", "PC8"),
        ("49", "PC9"), ("50", "PD0"), ("51", "PD1"), ("52", "PD2"),
        ("53", "PD3"), ("54", "PD4"), ("55", "PD5"), ("56", "PD6"),
        ("57", "PB3"), ("58", "PB4"), ("59", "PB5"), ("60", "PB6"),
        ("61", "PB7"), ("62", "PB8"), ("63", "PB9"), ("64", "PC10"),
    ],
}

# Footprint library:name pairs
FP = {
    "R0603": "Resistor_SMD:R_0603_1608Metric",
    "R1206": "Resistor_SMD:R_1206_3216Metric",
    "C0603": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "L0630": "Inductor_SMD:L_Changjiang_FXL0630",
    "L1040": "Inductor_SMD:L_Changjiang_FXL1040",
    "FUSE1206": "Fuse:Fuse_1206_3216Metric",
    "NTC0603": "Resistor_SMD:R_0603_1608Metric",
    "D_SMC": "Diode_SMD:D_SMC",
    "D_SMB": "Diode_SMD:D_SMB",
    "D_SOD323": "Diode_SMD:D_SOD-323",
    "D_SOD123F": "Diode_SMD:D_SOD-123F",
    "LED0603": "LED_SMD:LED_0603_1608Metric",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SOT23_6": "Package_TO_SOT_SMD:SOT-23-6",
    "SO8": "Package_SO:SOIC-8_5.3x6.2mm_P1.27mm",
    "SO8_SMALL": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "TSSOP8": "Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
    "HVSSOP10": "Package_SO:HVSSOP-10-1EP_3x3mm_P0.5mm_EP1.83x1.89mm",
    "LQFP64": "Package_QFP:LQFP-64_10x10mm_P0.5mm",
    "QFN29": "Package_DFN_QFN:Texas_RQM0029A_VQFN-29_4x4mm_P0.4mm",
    "USB_C": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    "MICROFIT3": "Connector_Molex:Molex_Micro-Fit_3.0_43650-0315_1x03_P3.00mm_Vertical",
    "HDR3": "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
    "HDR4": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    "HDR5": "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
    "BUTTON": "Button_Switch_SMD:SW_SPST_TL3342",
    "JUMPER3": "Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm",
    "TESTPOINT": "TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm",
    "MOUNTING": "MountingHole:MountingHole_2.7mm_M2.5_ISO14580_Pad",
    "JACK25": "tactical:Jack_2.5mm_Mono_THT",
}

# ---------------------------------------------------------------------------
# Component helper
# ---------------------------------------------------------------------------
COMPONENTS = []


def add(ref, value, sym, fp, block, pcb=None, lcsc="", desc=""):
    COMPONENTS.append({
        "ref": ref, "value": value, "symbol": sym, "footprint": fp,
        "block": block, "pcb": pcb, "lcsc": lcsc, "desc": desc,
    })


# ============================ CHARGER / BQ25798 =============================
add("U1", "BQ25798RQMR", "BQ25798", FP["QFN29"], "CHG",
    lcsc="C2876593", desc="I2C 1-4S 5A buck-boost charger, NVDC power path")
add("L1", "1uH 6A", "L", FP["L0630"], "CHG", desc="SW1-SW2 power inductor")
for ref, val in [("C1", "10uF/25V"), ("C2", "10uF/25V"), ("C3", "100nF/25V"),
                 ("C4", "10uF/25V"), ("C5", "10uF/25V"), ("C6", "10uF/25V"),
                 ("C7", "100nF/25V"), ("C8", "10uF/16V"), ("C9", "10uF/16V"),
                 ("C10", "10uF/16V"), ("C11", "10uF/16V"), ("C12", "10uF/16V"),
                 ("C13", "100nF/16V"), ("C14", "10uF/16V"), ("C15", "10uF/16V"),
                 ("C16", "4.7uF/10V"), ("C17", "47nF/16V"), ("C18", "47nF/16V"),
                 ("C19", "1nF/50V"), ("C20", "10nF/16V"), ("C21", "10nF/16V")]:
    add(ref, val, "C", FP["C0805"] if val.startswith(("10uF", "22uF")) else FP["C0603"], "CHG")
add("R1", "100k", "R", FP["R0603"], "CHG")
add("R2", "100k", "R", FP["R0603"], "CHG")
add("R3", "8.2k 1%", "R", FP["R0603"], "CHG", desc="PROG: 2S, 750kHz")
add("R4", "10k 1%", "R", FP["R0603"], "CHG", desc="TS pull-up to REGN")
add("RT1", "10k NTC 103AT", "NTC", FP["NTC0603"], "CHG", desc="Battery NTC")
add("R5", "100R", "R", FP["R0603"], "CHG", desc="BATP series resistor")
add("R6", "10k", "R", FP["R0603"], "CHG", desc="I2C SCL pull-up")
add("R7", "10k", "R", FP["R0603"], "CHG", desc="I2C SDA pull-up")
add("R8", "10k", "R", FP["R0603"], "CHG", desc="INT pull-up")
add("R9", "10k", "R", FP["R0603"], "CHG", desc="STAT pull-up")
add("R10", "10k", "R", FP["R0603"], "CHG", desc="CE pull-down (charge enabled)")

# ================================ USB ======================================
add("J4", "TYPE-C-31-M-12", "USB_C", FP["USB_C"], "USB", lcsc="C165948",
    desc="USB Type-C 16P receptacle")
add("F2", "3A 1206", "FUSE", FP["FUSE1206"], "USB", desc="VBUS fuse")
add("D4", "SMBJ12A", "D", FP["D_SMB"], "USB", desc="VBUS TVS")
add("U7", "USBLC6-2SC6", "USBLC6", FP["SOT23_6"], "USB", lcsc="C7519",
    desc="USB ESD protection")
add("U8", "CH340N", "CH340N", FP["SO8_SMALL"], "USB", lcsc="C2977777",
    desc="USB-UART bridge (G071 has no USB device peripheral)")
add("C65", "100nF", "C", FP["C0603"], "USB", desc="CH340N decoupling")
add("D2", "PESD5V0S1BL", "D", FP["D_SOD323"], "USB", desc="CC1 ESD")
add("D3", "PESD5V0S1BL", "D", FP["D_SOD323"], "USB", desc="CC2 ESD")
add("R11", "100k 1%", "R", FP["R0603"], "USB")
add("R12", "22k 1%", "R", FP["R0603"], "USB")
add("C22", "100nF", "C", FP["C0603"], "USB")
add("R13", "1M", "R", FP["R0603"], "USB", desc="Shield RC to GND")
add("C23", "10nF", "C", FP["C0603"], "USB", desc="Shield RC to GND")

# ============================ 3V3 / 5V BUCKS ===============================
add("U3", "TPS562201DDCR", "TPS562201", FP["SOT23_6"], "BUCK", lcsc="C90061",
    desc="3.3V 2A synchronous buck")
add("L2", "4.7uH 3A", "L", FP["L0630"], "BUCK")
add("C24", "10uF/16V", "C", FP["C0805"], "BUCK")
add("C25", "100nF/16V", "C", FP["C0603"], "BUCK")
add("C26", "22uF/10V", "C", FP["C0805"], "BUCK")
add("C27", "22uF/10V", "C", FP["C0805"], "BUCK")
add("C28", "100nF/16V", "C", FP["C0603"], "BUCK")
add("C29", "100nF/16V", "C", FP["C0603"], "BUCK")
add("R15", "100k", "R", FP["R0603"], "BUCK")
add("R16", "100k 1%", "R", FP["R0603"], "BUCK")
add("R17", "30.1k 1%", "R", FP["R0603"], "BUCK")
add("C30", "22pF C0G", "C", FP["C0603"], "BUCK")
add("U4", "TPS562201DDCR", "TPS562201", FP["SOT23_6"], "BUCK", lcsc="C90061",
    desc="5V 2A synchronous buck")
add("L3", "4.7uH 3A", "L", FP["L0630"], "BUCK")
add("C31", "10uF/16V", "C", FP["C0805"], "BUCK")
add("C32", "100nF/16V", "C", FP["C0603"], "BUCK")
add("C33", "22uF/10V", "C", FP["C0805"], "BUCK")
add("C34", "22uF/10V", "C", FP["C0805"], "BUCK")
add("C35", "100nF/16V", "C", FP["C0603"], "BUCK")
add("C36", "100nF/16V", "C", FP["C0603"], "BUCK")
add("R18", "100k", "R", FP["R0603"], "BUCK")
add("R19", "100k 1%", "R", FP["R0603"], "BUCK")
add("R20", "18.2k 1%", "R", FP["R0603"], "BUCK")
add("C37", "22pF C0G", "C", FP["C0603"], "BUCK")

# ================================ LASER ====================================
add("JP1", "5V/3V3 select", "JUMPER3", FP["JUMPER3"], "LASER",
    desc="Laser supply select: 1-2=5V, 2-3=3V3")
add("Q2", "AO3401A", "Q_PMOS", FP["SOT23"], "LASER", lcsc="C15127",
    desc="Laser high-side P-MOS switch")
add("Q3", "AO3400A", "Q_NMOS", FP["SOT23"], "LASER", lcsc="C20917",
    desc="Laser P-MOS gate driver")
add("R21", "100k", "R", FP["R0603"], "LASER")
add("R22", "100k", "R", FP["R0603"], "LASER")
add("R23", "1k", "R", FP["R0603"], "LASER")
add("R24", "100k", "R", FP["R0603"], "LASER")
add("C38", "10uF/10V", "C", FP["C0805"], "LASER")
add("C39", "100nF/10V", "C", FP["C0603"], "LASER")
add("D5", "SMF5.0A", "D", FP["D_SOD123F"], "LASER", desc="Laser rail TVS")
add("J2", "LASER 3P", "CONN3", FP["HDR3"], "LASER",
    desc="Laser module: 1=VCC,2=GND,3=EN (optional)")

# ============================== LED DRIVER =================================
add("U5", "LM3409HVMYX", "LM3409", FP["HVSSOP10"], "LED", lcsc="C529298",
    desc="P-FET buck LED controller, 75V")
add("Q4", "AO4407A", "Q_PMOS_SO8", FP["SO8"], "LED", lcsc="C16072",
    desc="LED buck high-side P-MOS")
add("R25", "10R", "R", FP["R0603"], "LED", desc="PGATE series resistor")
for ref in ("R26", "R27", "R28"):
    add(ref, "0.1R 1% 1206", "R", FP["R1206"], "LED",
        desc="Current sense 0.1R, 3 in parallel = 0.0333R")
add("L4", "10uH 5A", "L", FP["L0630"], "LED")
add("D1", "SS54", "D", FP["D_SMC"], "LED", desc="LED buck freewheel Schottky")
add("C40", "10uF/16V", "C", FP["C0805"], "LED")
add("C41", "10uF/16V", "C", FP["C0805"], "LED")
add("C42", "100nF/16V", "C", FP["C0603"], "LED")
add("C43", "10uF/16V", "C", FP["C0805"], "LED")
add("C44", "10uF/16V", "C", FP["C0805"], "LED")
add("C45", "100nF/16V", "C", FP["C0603"], "LED")
add("R29", "100k", "R", FP["R0603"], "LED", desc="UVLO top")
add("R30", "27k", "R", FP["R0603"], "LED", desc="UVLO bottom")
add("C46", "100nF", "C", FP["C0603"], "LED")
add("R31", "100k", "R", FP["R0603"], "LED", desc="IADJ: 100mV sense threshold")
add("C47", "10nF", "C", FP["C0603"], "LED")
add("R32", "100k", "R", FP["R0603"], "LED", desc="COFF resistor from VOUT")
add("C48", "22pF C0G", "C", FP["C0603"], "LED", desc="COFF capacitor")
add("C49", "1uF/16V", "C", FP["C0603"], "LED", desc="VCC bypass to VIN")
add("R33", "100k", "R", FP["R0603"], "LED", desc="EN pull-down (default off)")
add("J3", "LED 4P", "CONN4", FP["HDR4"], "LED",
    desc="LED head: 1=LED+,2=LED-,3=NTC,4=NTC-GND")
add("R34", "10k 1%", "R", FP["R0603"], "LED", desc="NTC pull-up")
add("R35", "1k", "R", FP["R0603"], "LED")
add("C50", "100nF", "C", FP["C0603"], "LED")

# ============================= BATTERY / 2S ================================
add("J1", "BAT 3P", "CONN3", FP["MICROFIT3"], "BATT",
    desc="Battery: 1=B+,2=BM,3=B-")
add("F1", "5A 1206", "FUSE", FP["FUSE1206"], "BATT", desc="Battery fuse")
add("U2", "HY2120-CB", "HY2120", FP["SOT23_6"], "BATT", lcsc="C116509",
    desc="2S protection IC 4.28V/2.9V")
add("Q1", "8205A", "Q_DUAL_NMOS", FP["TSSOP8"], "BATT", lcsc="C181100",
    desc="Dual N-MOSFET for 2S protection")
add("R36", "330R", "R", FP["R0603"], "BATT")
add("C51", "100nF", "C", FP["C0603"], "BATT")
add("R37", "330R", "R", FP["R0603"], "BATT")
add("C52", "100nF", "C", FP["C0603"], "BATT")
add("R38", "1k", "R", FP["R0603"], "BATT")
add("R39", "100R 1206", "R", FP["R1206"], "BATT", desc="Cell1 balance bleed")
add("Q5", "AO3400A", "Q_NMOS", FP["SOT23"], "BATT", lcsc="C20917",
    desc="Cell1 balance N-MOS")
add("R40", "100k", "R", FP["R0603"], "BATT")
add("R41", "100R 1206", "R", FP["R1206"], "BATT", desc="Cell2 balance bleed")
add("Q6", "AO3401A", "Q_PMOS", FP["SOT23"], "BATT", lcsc="C15127",
    desc="Cell2 balance P-MOS")
add("R42", "100k", "R", FP["R0603"], "BATT")
add("Q7", "AO3400A", "Q_NMOS", FP["SOT23"], "BATT", lcsc="C20917",
    desc="Cell2 balance level shift")
add("R43", "100k", "R", FP["R0603"], "BATT")
add("R44", "100k 1%", "R", FP["R0603"], "BATT")
add("R45", "100k 1%", "R", FP["R0603"], "BATT")
add("C53", "100nF", "C", FP["C0603"], "BATT")
add("R46", "100k 1%", "R", FP["R0603"], "BATT")
add("R47", "47k 1%", "R", FP["R0603"], "BATT")
add("C54", "100nF", "C", FP["C0603"], "BATT")

# ================================= MCU =====================================
add("U6", "STM32G071RBT6", "STM32G071RBT6", FP["LQFP64"], "MCU",
    lcsc="C432213", desc="Cortex-M0+ 128KB, UCPD1/2 (no USB device peripheral)")
for ref, val in [("C55", "100nF"), ("C56", "100nF"), ("C57", "4.7uF"),
                 ("C58", "1uF"), ("C59", "100nF"), ("C60", "100nF")]:
    add(ref, val, "C", FP["C0603"], "MCU")
add("R48", "10k", "R", FP["R0603"], "MCU", desc="NRST pull-up")
add("C61", "100nF", "C", FP["C0603"], "MCU")
add("R49", "10k", "R", FP["R0603"], "MCU", desc="BOOT0 pull-down")
add("R50", "10k", "R", FP["R0603"], "MCU", desc="Button pull-up")
add("C62", "100nF", "C", FP["C0603"], "MCU")
add("D7", "PESD3V3S1BL", "D", FP["D_SOD323"], "MCU", desc="Button ESD")
add("SW1", "TL3342", "BUTTON", FP["BUTTON"], "MCU")
add("R51", "10k", "R", FP["R0603"], "MCU", desc="Remote pull-up")
add("C63", "100nF", "C", FP["C0603"], "MCU")
add("D6", "PESD3V3S1BL", "D", FP["D_SOD323"], "MCU", desc="Remote ESD")
add("R52", "1k", "R", FP["R0603"], "MCU", desc="Remote series resistor")
add("J5", "REMOTE 2.5mm", "JACK25", FP["JACK25"], "MCU")
for ref, val in [("R53", "1k"), ("R54", "1k"), ("R55", "1k"), ("R56", "1k")]:
    add(ref, val, "R", FP["R0603"], "MCU")
add("LED1", "RED", "LED", FP["LED0603"], "MCU")
add("LED2", "YELLOW", "LED", FP["LED0603"], "MCU")
add("LED3", "GREEN", "LED", FP["LED0603"], "MCU")
add("LED4", "GREEN", "LED", FP["LED0603"], "MCU")
add("J6", "SWD 5P", "CONN5", FP["HDR5"], "MCU",
    desc="SWD: 1=3V3,2=SWDIO,3=SWCLK/BOOT0,4=NRST,5=GND")
add("R57", "1M", "R", FP["R0603"], "MCU", desc="Chassis to GND DC leak")
add("C64", "1nF/50V", "C", FP["C0603"], "MCU", desc="Chassis to GND HF")
for i, name in enumerate(("NRST", "BOOT0", "DBG_TX", "DBG_RX", "GND", "3V3", "CHASSIS"), 1):
    add(f"TP{i}", name, "TESTPOINT", FP["TESTPOINT"], "MCU")
for i in range(1, 5):
    add(f"H{i}", "M2.5", "MOUNTING", FP["MOUNTING"], "MCU")

# ---------------------------------------------------------------------------
# Nets
# ---------------------------------------------------------------------------
NETS = {}


def net(name, *pins):
    NETS.setdefault(name, []).extend(pins)


# --- battery / protection ---
net("VBAT_RAW", "J1.1", "F1.1")
net("VBAT_P", "F1.2", "U1.22", "U1.23", "R5.1", "R36.1", "R42.1", "R46.1", "Q6.2",
    "C14.1", "C15.1")
net("BAT_N_RAW", "J1.3", "Q1.2", "Q1.3", "U2.6", "C51.2", "C52.2", "R40.2", "Q5.2")
net("BM", "J1.2", "R37.1", "R39.1", "R44.1", "R41.2")
net("HY_VDD", "U2.5", "R36.2", "C51.1")
net("HY_VC", "U2.4", "R37.2", "C52.1")
net("HY_OD", "U2.1", "Q1.4")
net("PROT_DRAIN", "Q1.1", "Q1.8")
net("HY_OC", "U2.2", "Q1.5")
net("HY_CS", "U2.3", "R38.1")
net("BAL1_DRAIN", "R39.2", "Q5.3")
net("BAL1_EN", "U6.31", "Q5.1", "R40.1")
net("BAL2_DRAIN", "R41.1", "Q6.3")
net("BAL2_GATE", "Q6.1", "Q7.3", "R42.2")
net("BAL2_EN", "U6.32", "Q7.1", "R43.1")
net("CELL1_ADC", "R44.2", "R45.1", "C53.1", "U6.18")
net("PACK_ADC", "R46.2", "R47.1", "C54.1", "U6.19")

# --- charger / power path ---
net("USB_VBUS_CONN", "J4.A4", "J4.A9", "J4.B4", "J4.B9", "F2.1")
net("USB_VBUS", "F2.2", "D4.1", "U7.5", "U1.2", "U1.3", "U1.9", "R11.1",
    "C1.1", "C2.1", "C3.1")
net("VBUS_ADC", "R11.2", "R12.1", "C22.1", "U6.29")
net("PMID", "U1.29", "C4.1", "C5.1", "C6.1", "C7.1")
net("SW1_NODE", "U1.28", "L1.1", "C17.1")
net("SW2_NODE", "U1.26", "L1.2", "C18.1")
net("BTST1", "U1.4", "C17.2")
net("BTST2", "U1.19", "C18.2")
net("REGN", "U1.5", "C16.1", "R1.1", "R4.1")
net("TS", "U1.16", "R4.2", "RT1.1", "C20.1")
net("ILIM_HIZ", "U1.17", "R1.2", "R2.1", "C21.1")
net("PROG", "U1.20", "R3.1")
net("BATP", "U1.18", "R5.2")
net("SDRV", "U1.24", "C19.1")
net("CE", "U1.13", "R10.1", "U6.30")
net("CHG_STAT", "U1.1", "R9.1", "U6.63")
net("CHG_INT", "U1.21", "R8.1", "U6.62")
net("I2C_SCL", "U1.14", "R6.1", "U6.60")
net("I2C_SDA", "U1.15", "R7.1", "U6.61")
net("SYS_7V4", "U1.25", "C8.1", "C9.1", "C10.1", "C11.1", "C12.1", "C13.1",
    "U5.10", "C43.1", "C44.1", "C45.1", "R29.1", "C49.2",
    "U3.3", "C24.1", "C25.1", "R15.1", "U4.3", "C31.1", "C32.1", "R18.1",
    "R26.1", "R27.1", "R28.1", "U5.8")

# --- USB data / CC ---
net("CC1", "J4.A5", "D2.1", "U6.50", "U6.51")
net("CC2", "J4.B5", "D3.1", "U6.52", "U6.53")
net("USB_DP_CONN", "J4.A6", "J4.B6", "U7.1")
net("USB_DM_CONN", "J4.A7", "J4.B7", "U7.3")
net("USB_DP", "U7.6", "U8.1")
net("USB_DM", "U7.4", "U8.2")
net("SHIELD", "J4.S1", "R13.1", "C23.1")

# --- 3V3 buck ---
net("SW_3V3", "U3.2", "L2.1", "C29.2")
net("BST_3V3", "U3.6", "C29.1")
net("FB_3V3", "U3.4", "R16.2", "R17.1", "C30.2")
net("EN_3V3", "U3.5", "R15.2")
net("3V3", "L2.2", "C26.1", "C27.1", "C28.1", "R16.1", "C30.1",
    "U6.8", "U6.6", "U6.7", "C55.1", "C56.1", "C57.1", "C58.1", "C59.1", "C60.1",
    "R48.1", "R50.1", "R51.1", "R6.2", "R7.2", "R8.2", "R9.2",
    "R34.1", "JP1.3", "J6.1", "TP6.1", "U8.5", "U8.8", "C65.1")

# --- 5V buck ---
net("SW_5V", "U4.2", "L3.1", "C36.2")
net("BST_5V", "U4.6", "C36.1")
net("FB_5V", "U4.4", "R19.2", "R20.1", "C37.2")
net("EN_5V", "U4.5", "R18.2")
net("5V", "L3.2", "C33.1", "C34.1", "C35.1", "R19.1", "C37.1", "JP1.1")

# --- laser ---
net("LASER_VIN", "JP1.2", "Q2.2", "R21.1")
net("LASER_GATE", "Q2.1", "Q3.3", "R21.2")
net("LASER_PWR_EN", "U6.59", "Q3.1", "R22.1")
net("LASER_VCC", "Q2.3", "C38.1", "C39.1", "D5.1", "J2.1")
net("LASER_EN_MCU", "U6.58", "R23.1")
net("LASER_EN_CONN", "R23.2", "R24.1", "J2.3")

# --- LED driver ---
net("LED_PWM", "U6.17", "U5.3", "R33.1")
net("LED_UVLO", "U5.1", "R29.2", "R30.1", "C46.1")
net("LED_IADJ", "U5.2", "R31.1", "C47.1")
net("LED_COFF", "U5.4", "R32.2", "C48.1")
net("LED_PGATE_DRV", "U5.6", "R25.1")
net("LED_PGATE", "R25.2", "Q4.4")
net("LED_PFET_SRC", "U5.7", "Q4.1", "Q4.2", "Q4.3", "R26.2", "R27.2", "R28.2")
net("LED_SW", "Q4.5", "Q4.6", "Q4.7", "Q4.8", "L4.1", "D1.1")
net("LED_P", "L4.2", "C40.1", "C41.1", "C42.1", "R32.1", "J3.1")
net("LED_VCC", "U5.9", "C49.1")
net("NTC_TOP", "J3.3", "R34.2", "R35.1")
net("NTC_ADC", "R35.2", "C50.1", "U6.20")

# --- MCU / UI ---
net("NRST", "U6.12", "R48.2", "C61.1", "TP1.1", "J6.4")
net("SWCLK", "U6.46", "R49.1", "TP2.1", "J6.3")
net("SWDIO", "U6.45", "J6.2")
net("BUTTON", "U6.27", "R50.2", "C62.1", "D7.1", "SW1.1")
net("REMOTE", "U6.28", "R51.2", "C63.1", "D6.1", "R52.2")
net("J5_TIP", "J5.1", "R52.1")
net("PA4_LED1", "U6.21", "R53.1")
net("PA5_LED2", "U6.22", "R54.1")
net("PA6_LED3", "U6.23", "R55.1")
net("PA7_LED4", "U6.24", "R56.1")
net("LED1_A", "R53.2", "LED1.2")
net("LED2_A", "R54.2", "LED2.2")
net("LED3_A", "R55.2", "LED3.2")
net("LED4_A", "R56.2", "LED4.2")
net("DBG_TX", "U6.37", "TP3.1", "U8.7")
net("DBG_RX", "U6.42", "TP4.1", "U8.6")
net("CHASSIS", "R57.1", "C64.1", "TP7.1", "H1.1", "H2.1", "H3.1", "H4.1")

# --- grounds ---
net("GND",
    "U1.27", "U1.8", "U1.10", "U1.11",
    "C1.2", "C2.2", "C3.2", "C4.2", "C5.2", "C6.2", "C7.2",
    "C8.2", "C9.2", "C10.2", "C11.2", "C12.2", "C13.2", "C14.2", "C15.2",
    "C16.2", "C19.2", "C20.2", "C21.2", "R2.2", "R3.2", "RT1.2", "R10.2",
    "C22.2", "R12.2", "R13.2", "C23.2", "U7.2", "D2.2", "D3.2", "D4.2",
    "C24.2", "C25.2", "C26.2", "C27.2", "C28.2", "C31.2", "C32.2",
    "C33.2", "C34.2", "C35.2", "U3.1", "U4.1",
    "C38.2", "C39.2", "D5.2", "J2.2", "Q3.2", "R22.2", "R24.2",
    "U5.5", "U5.11", "C40.2", "C41.2", "C42.2", "C43.2", "C44.2", "C45.2",
    "R30.2", "R31.2", "C46.2", "C47.2", "C48.2", "R33.2",
    "C50.2", "J3.2", "J3.4", "D1.2",
    "Q1.6", "Q1.7", "R38.2", "R43.2", "Q7.2", "R45.2", "C53.2", "R47.2", "C54.2",
    "U6.9", "C55.2", "C56.2", "C57.2", "C58.2", "C59.2", "C60.2",
    "U8.3", "C65.2",
    "J4.A1", "J4.A12", "J4.B1", "J4.B12", "R17.2", "R20.2",
    "C61.2", "R49.2", "C62.2", "D7.2", "SW1.2", "C63.2", "D6.2", "J5.2",
    "LED1.1", "LED2.1", "LED3.1", "LED4.1", "J6.5", "R57.2", "C64.2", "TP5.1")

# C49.2 is SYS_7V4 (VCC bypass to VIN); it is already in SYS_7V4 above.

# ---------------------------------------------------------------------------
# Validate
# ---------------------------------------------------------------------------
def validate():
    refs = {}
    for c in COMPONENTS:
        if c["ref"] in refs:
            raise SystemExit(f"duplicate ref {c['ref']}")
        refs[c["ref"]] = c
    used = {}
    errors = []
    for n, plist in NETS.items():
        for p in plist:
            if "." not in p:
                errors.append(f"bad pin {p} in net {n}")
                continue
            r, pin = p.split(".", 1)
            if r not in refs:
                errors.append(f"net {n}: unknown ref {r}")
                continue
            c = refs[r]
            pins = PIN_DEFS[c["symbol"]]
            if pin not in [x[0] for x in pins]:
                errors.append(f"net {n}: {r} has no pin {pin}")
            used.setdefault((r, pin), []).append(n)
    for (r, pin), ns in used.items():
        if len(ns) > 1:
            errors.append(f"pin {r}.{pin} in multiple nets {ns}")
    for r, c in refs.items():
        for pin, _ in PIN_DEFS[c["symbol"]]:
            if (r, pin) not in used:
                # NC is allowed; report count only
                pass
    if errors:
        raise SystemExit("NET ERRORS:\n" + "\n".join(errors))
    return refs


if __name__ == "__main__":
    refs = validate()
    n_pins = sum(len(PIN_DEFS[c["symbol"]]) for c in COMPONENTS)
    n_conn = sum(len(v) for v in NETS.values())
    print(f"components={len(COMPONENTS)} pins={n_pins} connected={n_conn} nets={len(NETS)}")
    for r, c in refs.items():
        for pin, _ in PIN_DEFS[c["symbol"]]:
            if (r, pin) not in {(p.split('.')[0], p.split('.')[1]) for pl in NETS.values() for p in pl}:
                print(f"NC: {r}.{pin} ({c['value']})")
