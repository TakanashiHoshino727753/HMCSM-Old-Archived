# Bring-up and Test Plan

## 0. Safety

- 520 nm 5 mW is Class 3R. Do not look into the beam or its specular reflection.
  Use a label on the housing and keep the beam away from eyes.
- 10 W LED is bright and hot. Use the heatsink/zoom head during tests.
- 2S LiPo: check polarity before first connection. Use a current-limited supply
  initially (e.g., 7.4 V, 1 A limit) instead of the battery for first power-up.

## 1. Visual / assembly checks

1. Inspect U1 (BQ25798 QFN-29) and U6 (LQFP-64) for solder bridges; reflow if needed.
2. Verify U5 (HVSSOP-10) thermal pad is soldered to GND.
3. Verify Q4 (AO4407A) orientation, D1 (SS54) cathode mark, L4 orientation.
4. Verify J1 pin order B+/BM/B− matches the pack; J4 USB-C is not shorted.
5. Check RCS = 3 × 0.1 Ω in parallel (0.0333 Ω), R_EXT = 100 kΩ at U5 IADJ.
6. Confirm JP1 is bridged 1–2 (5 V laser) unless a 3.3 V module is used.
7. Verify mounting holes/CHASSIS are isolated from GND at DC (1 MΩ).

## 2. First power-up (no battery, current-limited supply)

1. Set supply to 7.4 V, 0.5 A limit; connect to J1 (B+/B−) with BM floating
   (or 2S pack). Check:
   - 3V3 rail: 3.25–3.35 V
   - 5 V rail: 4.85–5.15 V
   - SYS_7V4: ≈ supply voltage
   - MCU current: < 30 mA idle
2. Verify U6 is not hot; NRST ≈ 3.3 V; SWD IDCODE readable with ST-Link.
3. If 3V3 is missing, check U3 EN (should be pulled to SYS), FB divider
   (100 k / 30.1 k), and L2.

## 3. USB-C PD / charging

1. Connect a USB-C PD source (9 V/2 A capable) with a USB-C power meter.
2. Before PD, VBUS = 5 V; after negotiation, VBUS should rise to 9 V.
   - If it stays 5 V, check UCPD2 CC1/CC2 (PD0/PD2), DBCC ties (PD1/PD3),
     and `pd_ready` in `STAT?`.
3. Check BQ25798 I2C (0x6B): read REG1B/1C via UART `STAT?` (`vbus`, `chg_stat`).
4. With light off, charge current should be ~2 A (meter) or `charge_current_ma`.
5. With light on, charge current should drop to ~0.5 A (`charge_light_ma`).
6. Charge voltage should stop at 8.4 V; verify no cell exceeds 4.2 V.
7. Verify `CHG_STAT` sequence: trickle/precharge → fast charge → taper →
   termination (7).

## 4. 2S protection / balance

1. HY2120: verify Q1 gates (OD/OC) are high during normal operation.
2. Simulate over-discharge with a lab supply: light should turn off at 6.0 V
   (firmware) and HY2120 should cut around 5.8 V.
3. Balance test: apply 7.8 V with cell 1 = 4.05 V, cell 2 = 3.75 V (or use two
   supplies) and enable charging; verify BAL1_EN goes high and cell 1 bleeds
   ~42 mA through R39 until imbalance < 10 mV.
4. Reverse case: cell 2 higher → BAL2_EN high, P-MOS Q6 on.

## 5. LED driver

1. Connect a 3 V 3 A LED (or electronic load) to J3 LED+/LED−; attach NTC.
2. `LIGHT 1` → measure LED current: 3.0 A ± 5 %; Vf 3.0–3.4 V.
3. Check switching waveform at Q4 drain/L4 (should be ~250–300 kHz, no
   excessive ringing). Check Q4/D1 temperatures after 5 min.
4. `STROBE 1` → 10.0 Hz, 50 % duty (scope on LED current or EN).
5. `SET STROBE 80`, `SAVE`, reset → 8.0 Hz; `SET STROBE 120` → 12.0 Hz.
6. NTC test: heat NTC to ~75 °C → light derates to 50 % at 200 Hz; ~90 °C or
   open NTC → light off. Cool below 70 °C → recovers.
7. Low battery: set supply to 6.1 V → warning blink; 5.95 V → light off.

## 6. Laser

1. Connect 5 V 2-wire module to J2 pin 1/2 (leave pin 3 open). `LASER 1` →
   module turns on; `LASER 0` → off. Verify Q2 gate switching.
2. Long-press button → laser toggles; power-cycle → laser is off by default.
3. For a 3-wire module: `SET LASER3W 1`, `SAVE`; connect EN to J2 pin 3;
   verify PB4 drives EN.
4. Verify timeout: set `LASERTIMEOUT 10`, laser turns off after ~10 s.
5. Check 5 V rail stays within 4.85–5.15 V with laser on.

## 7. Button / remote / LEDs

1. Click: light on/off; double-click: strobe; long-press: laser.
2. Repeat with a 2.5 mm mono plug in J5 (tip shorted to sleeve = press).
3. Check 4 LEDs at 8.2 V (4), 7.8 V (3), 7.4 V (2), 6.8 V (1), 6.4 V (blink).
4. Charging animation and charge-done (4 steady).

## 8. Firmware update / recovery

1. UART bootloader: TP2 → 3.3 V, reset, release; STM32CubeProgrammer UART
   detects the CH340 COM port; flash `.bin` at 0x08000000.
2. SWD: connect J6; read/write with ST-Link; verify option bytes BOOT0 = 0.
3. Recovery: if firmware is bad, BOOT0 high + reset always enters ROM loader.

## 9. Environmental / production

- Conformal coating after functional test; mask J1–J6, SW1, SWD, test pads.
- Thermal soak: 10 W LED for 15 min in the housing; check LED MCPCB, Q4, D1,
  U5, L4 temperatures. Derate/cutoff should protect.
- Vibration: secure battery and LED harness; check J1/J3 solder joints.

## 10. Routing / DRC status

Final 4-layer board (`hardware/kicad/tactical-light.kicad_pcb`):

- Schematic ERC: 0 violations.
- KiCad DRC: 6 violations, 32 unconnected items.
  - 4 × `copper_edge_clearance`: J4 USB-C SHIELD pads/tracks at the top edge
    (connector overhangs the board; intentional).
  - 2 × `silk_over_copper`: J5 custom jack silk clipped by board edge (cosmetic).
  - 32 unconnected items: duplicate pads on U1 BQ25798 (pads 22/23 VBAT_P,
    25 SYS, 28 SW1, 29 PMID, 17 ILIM_HIZ, 18 BATP, 8 GND), J4 USB-C duplicate
    pads (A4/A9, A6/B6, A7/B7, A1/A12), plus short stubs on U5/U6/R26/R28/
    Q6/R41/C10/C11/C17/C18/R5/D2/D3.
- No copper clearance, drill, annular or hole violations.
- Finish the remaining airwires in KiCad (or run FreeRouting again) before
  fabrication.

See `hardware/production/routing-report.txt` for the full list. Re-run DRC:

```bash
kicad-cli pcb drc --format json -o hardware/production/drc.json \
  hardware/kicad/tactical-light.kicad_pcb
```
