# Tactical Light + Laser PCB (2S LiPo, 10 W LED, 520 nm 5 mW laser)

Complete prototype design package: KiCad 9 schematic/PCB, BOM, production files,
and STM32G071 firmware.

## Quick facts

- **Board**: 40 × 62 mm, 4-layer, double-sided SMT, four M2.5 mounting holes
- **Power**: 2S LiPo (7.4 V, 6.0–8.4 V), USB-C PD 9 V/2 A charging
- **Light**: 10 W 3 V LED (SST-40, 3 A), external MCPCB in zoom head
- **Laser**: 520 nm 5 mW Class 3R module, 5 V default (3.3 V jumper selectable)
- **MCU**: STM32G071RBT6 (single-chip USB-PD via UCPD2)
- **Programming**: USB-C → CH340N → USART1 (STM32 ROM UART bootloader) + SWD
- **Control**: one button + 2.5 mm remote jack; click = light, double = strobe, long = laser

> STM32G071 has UCPD but **no USB device peripheral**. A CH340N USB-UART bridge
> is therefore included; PD negotiation remains single-chip on the G071. See
> [docs/design-spec.md](docs/design-spec.md) §1 and §10.

## Directory layout

```
tactical-light-pcb/
├── hardware/
│   ├── kicad/                 KiCad 9 project
│   │   ├── tactical-light.kicad_pro
│   │   ├── tactical-light.kicad_sch
│   │   ├── tactical-light.kicad_pcb
│   │   ├── tactical.kicad_sym / tactical.pretty
│   │   └── tactical-light.dsn / .ses (autorouting)
│   ├── production/            BOM, CPL, Gerbers, drill files
│   └── fab-notes.md
├── firmware/
│   ├── src/                   Application + HAL glue
│   ├── Drivers/trimmed/       CMSIS, STM32G0 HAL, LL UCPD (trimmed)
│   ├── linker/                STM32G071RBTx flash linker script
│   ├── cmake/arm-none-eabi.cmake
│   ├── CMakeLists.txt
│   └── build/                 built .elf/.bin/.hex
├── docs/
│   ├── design-spec.md         requirements, selection, calculations, pin map
│   └── test-plan.md           bring-up and validation procedure
├── scripts/
│   ├── design_data.py         single source of truth (components + nets)
│   ├── gen_sch.py             KiCad schematic/BOM generator
│   ├── gen_pcb.py             KiCad PCB placement/netclass generator
│   ├── import_ses.py          import FreeRouting SES + fill GND planes
│   └── export_prod.sh         Gerber/drill/pos/DRC export
```

## Open the hardware

```bash
kicad-cli sch erc hardware/kicad/tactical-light.kicad_sch   # 0 violations
kicad-cli pcb drc hardware/kicad/tactical-light.kicad_pcb
```

Or open `hardware/kicad/tactical-light.kicad_pro` in KiCad 9.

## Build the firmware

```bash
cd firmware
cmake -S . -B build -G Ninja -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake
cmake --build build
# outputs: build/tactical_light_fw.elf / .bin / .hex
```

## Flash the firmware

**UART bootloader (same USB-C cable)**:
1. Connect USB-C; host sees CH340N COM port.
2. Short TP2 (BOOT0) to 3.3 V (TP6), pulse reset (TP1 to GND), then release.
3. STM32CubeProgrammer → UART → COM port, 115200 8N1 → download
   `firmware/build/tactical_light_fw.bin` at `0x08000000`.
4. Power-cycle.

**SWD**: J6 = 3V3 / SWDIO / SWCLK / NRST / GND with ST-Link.

## Serial protocol

115200 8N1, text commands: `STAT?`, `CFG?`, `LIGHT 0|1`, `STROBE 0|1`,
`LASER 0|1`, `SET <key> <val>`, `SAVE`, `DEFAULTS`, `HELP`.

## Status / caveats

- Schematic: **ERC 0 violations**.
- PCB: 173 footprints placed, 40 × 62 mm, 4-layer; routed with FreeRouting
  (1938 track/via objects, GND planes on In1.Cu and B.Cu).
- DRC: **6 violations** (4 × USB-C shield pad edge clearance, 2 × J5 silk
  clipping) and **32 unconnected items** (mostly duplicate pads on U1 BQ25798
  and J4 USB-C, plus a few short power/signal stubs). No copper clearance,
  drill, annular or hole violations. See
  [hardware/production/routing-report.txt](hardware/production/routing-report.txt)
  and [hardware/production/drc.json](hardware/production/drc.json).
  Finish the remaining airwires in KiCad before fabrication.
- Gerbers, drill files, BOM and pick-and-place are in `hardware/production/`.
- The 2.5 mm jack footprint is generic; verify against the purchased part.
- CH340N is required because STM32G071 lacks USB FS. If USB DFU is mandatory,
  swap to STM32G0B1RBT6 and re-spin.
- Firmware builds to 31 KB flash / 4.8 KB RAM; `.elf/.bin/.hex` in
  `firmware/build/`.
