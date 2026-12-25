# Firmware — Tactical Light + Laser

STM32G071RBT6 bare-metal HAL/LL firmware. Built with CMake + arm-none-eabi-gcc.

## Build

```bash
cmake -S . -B build -G Ninja -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake
cmake --build build
```

Outputs: `build/tactical_light_fw.elf`, `.bin`, `.hex`, `tactical_light.map`.

Requirements: `gcc-arm-none-eabi` and `libnewlib-arm-none-eabi` (Ubuntu packages).

## Flash

- **UART ROM bootloader (via USB-C → CH340N)**: short TP2 (BOOT0) to 3.3 V,
  pulse NRST, release; use STM32CubeProgrammer UART on the CH340 COM port,
  115200 8N1, download `build/tactical_light_fw.bin` at `0x08000000`.
- **SWD**: J6 (3V3/SWDIO/SWCLK/NRST/GND) with ST-Link.

## Source layout

| File | Purpose |
|---|---|
| `src/main.c` | 64 MHz PLL clock, init, main loop |
| `src/app.c` | light/laser state machine, button/remote, ADC, BQ25798, balance, LEDs |
| `src/adc.c` | ADC1 single conversions, cell/pack/VBUS/NTC conversion |
| `src/bq25798.c` | I2C driver + 2S charger configuration |
| `src/pd_sink.c` | Minimal USB-PD sink over UCPD2 LL (9 V/2 A request, GoodCRC, CRC32) |
| `src/uart_proto.c` | USART1 115200 command protocol (CH340N COM port) |
| `src/config.c` | Flash config at 0x0801F800 with checksum |
| `src/stm32g0xx_it.c` | SysTick, USART1, UCPD1/2 IRQ handlers |
| `src/board.h` | Pin map |

## Behavior

- Click: light steady 10 W on/off.
- Double click: enter/exit 10 Hz strobe (default 50 % duty).
- Long press (800 ms): toggle laser. Laser is off at power-up; optional timeout.
- Low battery (< 6.0 V): light/laser off; clears above 6.6 V.
- NTC > 75 °C: light 50 % at 200 Hz; > 90 °C or NTC open/short: light off.
- Charging: BQ25798 2S 8.4 V; 2 A when light off, 0.5 A when light on;
  requests 9 V if the source advertises a 9 V PDO with ≥ 1.5 A.
- Balancing: during charging, bleeds the higher cell through 100 Ω with
  30 mV start / 10 mV stop hysteresis.

## UART protocol

115200 8N1, newline-terminated text:

```
STAT?
CFG?
LIGHT 0|1
STROBE 0|1
LASER 0|1
SET STROBE 100       # 10.0 Hz (0.1 Hz units)
SET DUTY 50
SET LOWBATT 6000
SET WARN 6600
SET DERATE 75
SET CUTOFF 90
SET CHG 2000
SET CHGLIGHT 500
SET LASER3W 1
SET LASERTIMEOUT 300
SAVE
DEFAULTS
HELP
```

## Notes

- STM32G071 has no USB device peripheral; the CH340N provides the USB-C COM
  port. PD negotiation is still handled by the G071 UCPD2 peripheral.
- `HAL_UART_RxCpltCallback` feeds a 512-byte ring buffer; commands are parsed
  in the main loop.
- The PD sink is a minimal implementation (fixed-supply PDO only, no PPS/EPR).
  It sends GoodCRC for every valid message and retries the request twice.
