# Fabrication / Assembly Notes

## PCB

- Size: 40.0 × 62.0 mm, 4-layer, 1.6 mm thickness.
- Stack-up (suggested): F.Cu / 0.2 mm prepreg / In1.Cu GND / 0.8 mm core /
  In2.Cu / 0.2 mm prepreg / B.Cu.
- Copper: 1 oz (35 µm) all layers; 2 oz optional for thermal.
- Min track/space: 0.15/0.15 mm; min via 0.45/0.20 mm.
- Surface finish: ENIG preferred (QFN/LQFP and fine-pitch 0.4 mm QFN-29).
- Solder mask: both sides, green or black; silkscreen white.
- Four M2.5 mounting holes, non-plated, pads on CHASSIS net (1 MΩ // 1 nF to GND).
- No controlled impedance required (USB FS full-speed only, short traces).
- Edge clearance: USB-C shield pads sit at the top edge (connector overhang);
  this is intentional.

## Assembly

- Double-sided SMT. Top: U1–U8, Q1–Q7, D1–D7, L1–L4, connectors, LEDs, button.
  Bottom: 0603/0805/1206 passives, test points, CH340N U8.
- U1 BQ25798 (VQFN-HR 29, 0.4 mm) and U6 (LQFP-64, 0.5 mm) need stencil +
  reflow. U5 HVSSOP-10 thermal pad should be soldered to GND with vias.
- Recommended order: reflow bottom first (low-mass passives + U8), then top
  (power stages + MCU). Hand-solder connectors (J1–J6, SW1, JP1) after reflow.
- Do not populate H1–H4 (holes only); use plastic screws or insulating washers
  if the housing is anodized and chassis contact is not desired.
- JP1: bridge 1–2 for 5 V laser (default); bridge 2–3 for 3.3 V laser module.
- J1 pin order: 1 = B+, 2 = BM, 3 = B−. Use a 3-wire 2S pack with midpoint.
- J3: 1 = LED+, 2 = LED−, 3 = NTC, 4 = NTC-GND. Keep the 3 A LED return and
  NTC return separate at the board (star to GND).
- J2: 1 = laser VCC, 2 = GND, 3 = EN (optional for 3-wire module).
- J6 SWD: 1 = 3V3, 2 = SWDIO, 3 = SWCLK/BOOT0, 4 = NRST, 5 = GND.
- TP1 NRST, TP2 BOOT0, TP3 TX, TP4 RX, TP5 GND, TP6 3V3, TP7 CHASSIS.

## Thermal

- U1, U5, Q4, D1, L4 are the main heat sources. Use 2 oz copper or add thermal
  vias under U1/U5 thermal pads.
- The LED is external on an MCPCB in the zoom head; ensure the MCPCB base is
  electrically isolated from LED+/LED− and thermally coupled to the housing.
- 10 W continuous: expect Q4/D1/L4 to warm; verify with the NTC derate/cutoff.

## Safety / compliance

- Laser: 520 nm 5 mW Class 3R. Add warning label on the housing and in the
  manual. Do not stare into the beam.
- Battery: 2S LiPo with 3-wire midpoint; HY2120 provides OV/UV/OC; firmware
  cuts at 6.0 V. Verify pack polarity before connecting.
- USB-C PD: 9 V/2 A. BQ25798 VAC_OVP is set to 12 V in firmware; do not use
  > 12 V adapters.
