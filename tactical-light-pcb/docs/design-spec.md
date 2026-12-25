# Tactical Light + Laser PCB — Design Specification

Version 1.0 · 2026-12-25 · KiCad 9.0.9

## 1. Requirements (confirmed)

| Item | Decision |
|---|---|
| Battery | 2S LiPo 7.4 V nominal (6.0–8.4 V), 3-wire pack B+/BM/B−, 3000–10000 mAh |
| Charging | USB-C PD 9 V / 1.5–2 A, onboard charger + power path, use while charging |
| Light | 10 W 3 V LED (Luminus SST-40, 3 A, ~1000 lm), external MCPCB in zoom head |
| Laser | 520 nm 5 mW Class 3R finished module, 5 V default (3.3 V selectable), 2/3-wire compatible |
| MCU | STM32G071RBT6 (LQFP64, 128 KB), single-chip USB-PD via UCPD2 |
| Programming | USB-C cable → CH340N → USART1 (STM32 ROM UART bootloader) + SWD header |
| Button | One tactile button + 2.5 mm mono remote jack, same logic |
| Logic | click: light on/off; double-click: 10 Hz strobe; long-press: laser on/off; laser off at power-up; light+laser can be on together |
| Gauge | 4 LEDs (1 red, 1 yellow, 2 green) |
| Protection | 6.6 V warning, 6.0 V cutoff; NTC 75 °C derate / 90 °C cutoff; HY2120 2S OV/UV/OC |
| Housing | metal, 1 MΩ // 1 nF to GND (CHASSIS), board ≤ 42.4 × 63.6 mm |
| Board | 40 × 62 mm, 4-layer, 1.6 mm, double-sided SMT |
| Environment | outdoor tactical, −20…60 °C, conformal coating, ESD/TVS |

> **Important hardware note**: STM32G071 has UCPD (USB-PD) but **no USB 2.0 device
> peripheral**. To keep the STM32G071 single-chip PD solution, a **CH340N** USB-UART
> bridge (U8) is added. The USB-C data pair goes to CH340N, which drives USART1
> (PA9/PA10). Firmware updates use the STM32 ROM **UART bootloader** (BOOT0 high,
> then reset) through the same USB-C cable, or SWD (J6) for development/recovery.
> PD negotiation (9 V) is still done entirely by STM32G071 UCPD2.

## 2. Block diagram / power tree

```
USB-C 5–9 V ──F2 3A──TVS──► BQ25798 (I2C, 1–4S, 5A buck-boost, NVDC)
                                  │  ▲
                                  │  └─ PD 9V request: STM32G071 UCPD2 (CC1/CC2)
                                  ├─ BAT+ ◄── 2S LiPo (B+/BM/B−)
                                  │            └─ HY2120 + 8205A low-side protection
                                  └─ SYS 6.0–8.4 V
                                       ├─ LM3409 + AO4407A + 10 µH → 10 W LED (3 A)
                                       ├─ TPS562201 → 5 V  (laser rail, JP1 select)
                                       ├─ TPS562201 → 3.3 V (MCU / logic / laser option)
                                       └─ laser load switch AO3401A → J2
```

- **Adapter priority / battery supplement**: BQ25798 NVDC. When the light is on,
  firmware lowers charge current to `charge_light_ma` (default 500 mA) so a
  9 V/2 A adapter can supply the 10 W light plus electronics.
- **Low-voltage**: firmware turns off light/laser at 6.0 V; HY2120 cuts at ~2.9 V/cell.
- **2S balance**: MCU reads BM (cell 1) and VBAT+ (pack); cell 2 = pack − cell 1.
  During charging, if imbalance > 30 mV the higher cell is bled through 100 Ω
  (~42 mA) until < 10 mV. Cell 1 uses low-side N-MOS; cell 2 uses P-MOS + N-MOS level shift.

## 3. Selection table

| Ref | Part | Package | LCSC | Notes |
|---|---|---|---|---|
| U1 | BQ25798RQMR | VQFN-HR 29 4×4 | C2876593 | 9 V PD input, 2S 8.4 V, 2 A charge |
| U2 | HY2120-CB | SOT-23-6 | C116509 | 4.28 V OV, 2.9 V UV, 200 mV OC |
| U3/U4 | TPS562201DDCR | SOT-23-6 | C90061 | 3.3 V / 5 V 2 A buck, 0.768 V ref |
| U5 | LM3409HVMYX/NOPB | HVSSOP-10 | C529298 | PFET buck LED controller, EN PWM |
| U6 | STM32G071RBT6 | LQFP-64 10×10 | C432213 | 64 MHz, 128 KB, UCPD2 |
| U7 | USBLC6-2SC6 | SOT-23-6 | C7519 | USB D+/D−/VBUS ESD |
| U8 | CH340N | SOP-8 | C2977777 | USB-UART, built-in clock, 3.3 V supply |
| Q1 | 8205A | TSSOP-8 | C181100 | dual N-MOS, 2S protection |
| Q4 | AO4407A | SO-8 | C16072 | −30 V −12 A LED buck PFET |
| Q2/Q6 | AO3401A | SOT-23 | C15127 | laser switch / cell-2 balance P-MOS |
| Q3/Q5/Q7 | AO3400A | SOT-23 | C20917 | level shift / balance N-MOS |
| J4 | TYPE-C-31-M-12 | 16P SMD | C165948 | USB-C receptacle |
| J1 | Molex 43650-0315 | 3P 3.0 mm THT | — | B+/BM/B− |
| J3 | 1×04 2.54 THT | — | — | LED+/LED−/NTC/NTC-GND |
| J2 | 1×03 2.54 THT | — | — | Laser VCC/GND/EN |
| J5 | 2.5 mm mono jack | custom THT | — | Remote switch (tip/sleeve) |
| J6 | 1×05 2.54 THT | — | — | SWD: 3V3/SWDIO/SWCLK/NRST/GND |
| SW1 | TL3342 | SMD 6×6 | — | Main button |
| L1 | 1 µH 6 A | FXL0630 | — | BQ25798 inductor |
| L2/L3 | 4.7 µH 3 A | FXL0630 | — | 3.3 V / 5 V buck inductors |
| L4 | 10 µH 5 A | FXL0630 | — | LED buck inductor |
| D1 | SS54 | SMC | — | LED freewheel Schottky |
| D4 | SMBJ12A | SMB | — | VBUS TVS |
| D5 | SMF5.0A | SOD-123F | — | Laser rail TVS |
| D2/D3 | PESD5V0S1BL | SOD-323 | — | CC1/CC2 ESD |
| D6/D7 | PESD3V3S1BL | SOD-323 | — | Remote/button ESD |

Passives: 0603 resistors/capacitors unless noted; 0805 for 10/22 µF; 1206 for
0.1 Ω sense, 100 Ω balance bleed, 5 A/3 A fuses.

## 4. Key design calculations

### 4.1 LED driver (LM3409)

- LED: SST-40, Vf ≈ 3.0–3.4 V, 3.0 A (10 W).
- Current sense: IADJ resistor 100 kΩ → `V_CST = 1 µA × 100 kΩ = 100 mV`.
  RCS = 3 × 0.1 Ω in parallel = 0.0333 Ω → `I_LED = 100 mV / 0.0333 Ω = 3.0 A`.
  Sense loss ≈ 0.30 W.
- PFET: AO4407A (−30 V, −12 A, ~13 mΩ @ −4.5 V).
- Inductor 10 µH / 5 A; ripple at 7.4 V in, 3.3 V out, ~280 kHz ≈ 0.6–0.8 A.
- COFF: R_OFF = 100 kΩ from LED+ to COFF, C_OFF = 22 pF C0G (+ ~20 pF pin
  parasitic), t_OFF ≈ −R·C·ln(1 − 1.24/V_OUT) ≈ 2 µs, f ≈ 250–300 kHz.
- UVLO: 100 kΩ / 27 kΩ → turn-on ≈ 5.8 V (below 6.0 V firmware cutoff).
- EN pin: 3.3 V logic, 100 kΩ pull-down (default off). TIM2_CH1 (PA0) generates:
  - on: 100 % (CCR > ARR)
  - strobe: `strobe_hz_x10` (default 10.0 Hz), `strobe_duty_pct` (default 50 %)
  - over-temp derate: 200 Hz, 50 %
- Output capacitance: 2 × 10 µF + 0.1 µF; input 2 × 10 µF + 0.1 µF.

### 4.2 Charger (BQ25798)

| Register | Value | Meaning |
|---|---|---|
| REG10 | 0xA0 | VAC_OVP = 12 V, watchdog disabled |
| REG00 | 0x0E | VSYSMIN = 2.5 V + 14 × 0.25 V = 6.0 V |
| REG01/02 | 840 | VREG = 8.4 V (2S) |
| REG03/04 | 200 → 50 | ICHG = 2.0 A (light off) / 0.5 A (light on) |
| REG05 | 46 | VINDPM = 4.6 V (allows 5 V fallback charging) |
| REG06/07 | 200 | IINDPM = 2.0 A |
| REG0A[7:6] | 01 | 2S cell count |
| REG0F[5] | 1 | EN_CHG = 1 |

- PROG resistor 8.2 kΩ → 2S, 750 kHz POR default.
- ILIM_HIZ divider 100 kΩ / 100 kΩ from REGN → ~2.5 V → ~1.9 A hardware clamp.
- TS: 10 kΩ 1 % from REGN + 10 kΩ 103AT NTC to GND.
- BATP: 100 Ω series to VBAT+.
- I2C address 0x6B (7-bit) / 0xD6 (8-bit HAL).
- Status: REG1B bit0 VBUS present, bit3 PG; REG1C[7:5] CHG_STAT.

### 4.3 ADC dividers

| Signal | Divider | Full-scale |
|---|---|---|
| CELL1 (BM) | 100 k / 100 k | 4.2 V → 2.1 V |
| PACK (VBAT+) | 100 k / 47 k | 8.4 V → 2.69 V |
| VBUS | 100 k / 22 k | 9 V → 1.62 V |
| NTC | 10 k pull-up to 3.3 V | 10 k 103AT to GND |

### 4.4 3.3 V / 5 V bucks (TPS562201)

- Vref = 0.768 V.
- 3.3 V: 100 k / 30.1 k → 3.32 V.
- 5 V: 100 k / 18.2 k → 4.99 V.
- 4.7 µH, 2 × 22 µF output, 10 µF + 0.1 µF input, 22 pF feed-forward.

## 5. MCU pin map (STM32G071RBT6, LQFP64)

| Pin | Name | Net / function |
|---|---|---|
| 17 | PA0 | LED_PWM (TIM2_CH1 → LM3409 EN) |
| 18 | PA1 | CELL1_ADC |
| 19 | PA2 | PACK_ADC |
| 20 | PA3 | NTC_ADC |
| 21–24 | PA4–PA7 | LED1–LED4 (active high) |
| 27 | PB0 | BUTTON (active low) |
| 28 | PB1 | REMOTE (active low) |
| 29 | PB2 | VBUS_ADC |
| 30 | PB10 | CHG_CE (high = disable charge) |
| 31 | PB11 | BAL1_EN |
| 32 | PB12 | BAL2_EN |
| 37 | PA9 | DBG_TX / USART1_TX → CH340 RXD |
| 42 | PA10 | DBG_RX / USART1_RX ← CH340 TXD |
| 43–44 | PA11/PA12 | NC (G071 has no USB device) |
| 45 | PA13 | SWDIO |
| 46 | PA14/BOOT0 | SWCLK / BOOT0 (10 k pull-down, TP2 to 3.3 V for bootloader) |
| 50 | PD0 | UCPD2_CC1 |
| 51 | PD1 | UCPD2_DBCC1 (tied to CC1) |
| 52 | PD2 | UCPD2_CC2 |
| 53 | PD3 | UCPD2_DBCC2 (tied to CC2) |
| 58 | PB4 | LASER_EN (to J2 pin 3, optional 3-wire) |
| 59 | PB5 | LASER_PWR_EN (AO3400A → AO3401A high-side switch) |
| 60 | PB6 | I2C1_SCL → BQ25798 |
| 61 | PB7 | I2C1_SDA → BQ25798 |
| 62 | PB8 | CHG_INT |
| 63 | PB9 | CHG_STAT |
| 6/7/8/9 | VBAT/VREF+/VDD/VSS | 3.3 V / GND |
| 12 | NRST | 10 k pull-up + 100 nF + TP1 |

## 6. Connectors

| Connector | Pinout |
|---|---|
| J1 battery | 1 = B+, 2 = BM, 3 = B− |
| J2 laser | 1 = LASER_VCC, 2 = GND, 3 = LASER_EN (optional) |
| J3 LED head | 1 = LED+, 2 = LED− (GND), 3 = NTC, 4 = NTC-GND |
| J4 USB-C | VBUS A4/A9/B4/B9, GND A1/A12/B1/B12, CC1 A5, CC2 B5, D+ A6/B6, D− A7/B7 |
| J5 remote | tip = REMOTE, sleeve = GND (2.5 mm mono) |
| J6 SWD | 1 = 3V3, 2 = SWDIO, 3 = SWCLK/BOOT0, 4 = NRST, 5 = GND |
| JP1 laser rail | 1–2 = 5 V, 2–3 = 3.3 V (default 1–2) |

## 7. Mechanical / insulation

- Board 40 × 62 mm, 4-layer, 1.6 mm, 1 oz copper, ENIG or HASL.
- Four M2.5 mounting holes H1–H4, pads on CHASSIS net.
- CHASSIS connects to GND through R57 1 MΩ // C64 1 nF.
- Isolate the laser module metal case and Type-C shell from the housing if a
  true floating chassis is required; LED MCPCB base must be electrically
  isolated from LED+/LED− (standard MCPCB dielectric) and NTC must be insulated.
- Conformal coating recommended for outdoor use; connectors and SWD/JTAG
  should be masked.
- Top side: power stages, MCU, connectors. Bottom side: passives, test points,
  CH340N. Double-sided SMT assembly.

## 8. Firmware behavior

- **Light**: single click toggles steady 10 W; double click enters/exits 10 Hz
  strobe; long press toggles laser. Light and laser can be on together.
- **Laser**: off at power-up; long-press only; optional timeout
  (`laser_timeout_s`, default 300 s, 0 = disabled). `laser_3wire` selects
  whether PB4 EN is driven.
- **Battery gauge**: 4 LEDs at 8.0/7.6/7.2/6.6 V; charging animates top LED;
  charge-done shows 4 steady; low battery blinks LED1 at 2 Hz.
- **Protection**: < 6.0 V light/laser off; > 6.6 V clears. NTC > 75 °C derates
  light to 50 % at 200 Hz; > 90 °C or NTC open/short turns light off.
- **Charge management**: BQ25798 2S 8.4 V; 2 A charge when light off, 0.5 A
  when light on; 9 V PD requested if source advertises 9 V ≥ 1.5 A, else 5 V.
- **Balance**: during charging, 100 Ω bleed on the higher cell, 30 mV start /
  10 mV stop hysteresis.
- **Config**: stored in last flash page (0x0801F800), CRC-checked, default
  values restored if invalid.

### UART protocol (115200 8N1, CH340N COM port)

Text lines ending in `\n`:

```
STAT?                    → JSON status
CFG?                     → JSON config
LIGHT 0|1                → light off/steady on
STROBE 0|1               → strobe off/on
LASER 0|1                → laser off/on
SET <key> <value>        → change config in RAM
SAVE                     → write config to flash
DEFAULTS                 → restore defaults (RAM, use SAVE)
HELP                     → command list
```

Keys: `STROBE` (0.1 Hz units, default 100 = 10.0 Hz), `DUTY` (%), `LOWBATT`
(mV), `WARN` (mV), `DERATE` (°C), `CUTOFF` (°C), `CHG` (mA), `CHGLIGHT` (mA),
`LASER3W` (0/1), `LASERTIMEOUT` (s).

## 9. Firmware update

1. Connect USB-C cable (data + power). Host sees CH340N COM port.
2. Short TP2 (BOOT0/SWCLK) to 3.3 V (TP6) and press reset (TP1 to GND) — or
   power-cycle while TP2 is high.
3. Use STM32CubeProgrammer in UART mode on the CH340 COM port (115200 8N1) to
   flash `firmware/build/tactical_light_fw.bin` / `.hex` at 0x08000000.
4. Alternatively use SWD header J6 with ST-Link.

## 10. Known limitations / notes

- CH340N is an addition because STM32G071 has no USB device peripheral. PD is
  still single-chip UCPD2. If USB DFU is mandatory, replace MCU with
  STM32G0B1RBT6 (LQFP64, USB_DRD_FS + UCPD) and re-spin the board.
- The 2.5 mm jack footprint is a generic 3-pin THT footprint; verify against
  the purchased jack and adjust if needed.
- The BQ25798 PROG/TS/ILIM values assume 2S 8.4 V and 103AT NTC.
- Board routing/DRC status: schematic ERC 0; routed 4-layer board has 6 DRC
  violations (4 USB-C shield edge clearance, 2 J5 silk) and 32 unconnected
  items (mostly duplicate pads on U1 BQ25798 and J4 USB-C). No copper
  clearance/drill/annular/hole violations. See
  `hardware/production/routing-report.txt` and `drc.json`. Finish the remaining
  airwires before fabrication.
