#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate KiCad 9 schematic, symbol library, project file and BOM."""
from __future__ import annotations
import csv
import json
import math
import os
import uuid
from pathlib import Path

import design_data as dd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "hardware" / "kicad"
PROD = ROOT / "hardware" / "production"
OUT.mkdir(parents=True, exist_ok=True)
PROD.mkdir(parents=True, exist_ok=True)

PROJECT = "tactical-light"
ROOT_UUID = str(uuid.uuid4())

BLOCKS = {
    "CHG":   ("BQ25798 CHARGER / POWER PATH", 0, 0, 1, 1),
    "USB":   ("USB-C PD / CH340N UART",       0, 1, 1, 1),
    "BUCK":  ("3.3V / 5V BUCKS",              0, 2, 1, 1),
    "LASER": ("LASER 5mW 520nm",              1, 0, 1, 1),
    "LED":   ("10W LED BUCK DRIVER",          1, 1, 1, 1),
    "BATT":  ("2S BATTERY PROTECTION / BALANCE", 1, 2, 1, 1),
    "MCU":   ("STM32G071 / UI / SWD",         2, 0, 2, 1),
}

PAGE_W, PAGE_H = 1189.0, 841.0
MARGIN = 12.0
COLS, ROWS = 3, 3
REG_W = (PAGE_W - 2 * MARGIN) / COLS
REG_H = (PAGE_H - 2 * MARGIN) / ROWS


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def snap(v: float) -> float:
    return round(v / 1.27) * 1.27


def pin_layout(sym_name: str, pins):
    """Return (W, H, pin_meta) where pin_meta[number] = (x_lib, y_lib, side)."""
    n = len(pins)
    if sym_name == "STM32G071RBT6":
        # 4 sides: 1-16 L, 17-32 B, 33-48 R, 49-64 T
        W, H = 50.8, 45.72
        meta = {}
        for i, (num, name) in enumerate(pins):
            if i < 16:
                y = (15 * 2.54) / 2 - i * 2.54
                meta[num] = (-W / 2 - 2.54, y, "L")
            elif i < 32:
                k = i - 16
                x = -(15 * 2.54) / 2 + k * 2.54
                meta[num] = (x, -H / 2 - 2.54, "B")
            elif i < 48:
                k = i - 32
                y = (15 * 2.54) / 2 - k * 2.54
                meta[num] = (W / 2 + 2.54, y, "R")
            else:
                k = i - 48
                x = -(15 * 2.54) / 2 + k * 2.54
                meta[num] = (x, H / 2 + 2.54, "T")
        return W, H, meta

    if n == 1:
        left, right = 1, 0
    elif n == 2:
        left, right = 1, 1
    elif n == 3:
        left, right = 1, 2
    else:
        left = math.ceil(n / 2)
        right = n - left

    k = max(left, right)
    if n == 2:
        W = 5.08
    elif n <= 4:
        W = 15.24
    elif n <= 6:
        W = 20.32
    elif n <= 8:
        W = 20.32
    elif n <= 10:
        W = 25.4
    elif n <= 12:
        W = 25.4
    elif n <= 17:
        W = 35.56
    elif n <= 32:
        W = 40.64
    else:
        W = 50.8
    H = k * 2.54 + 5.08
    meta = {}
    for i, (num, name) in enumerate(pins):
        if i < left:
            y = ((left - 1) * 2.54) / 2 - i * 2.54
            meta[num] = (-W / 2 - 2.54, y, "L")
        else:
            j = i - left
            y = ((right - 1) * 2.54) / 2 - j * 2.54
            meta[num] = (W / 2 + 2.54, y, "R")
    return W, H, meta


def make_symbol_lib_entry(sym_name: str, pins, hide_pin_text: bool):
    W, H, meta = pin_layout(sym_name, pins)
    lines = []
    lines.append(f'    (symbol "tactical:{sym_name}"')
    if hide_pin_text:
        lines.append('      (pin_numbers (hide yes))')
        lines.append('      (pin_names (offset 0) (hide yes))')
    else:
        lines.append('      (pin_numbers (hide no))')
        lines.append('      (pin_names (offset 0.254))')
    lines.append('      (exclude_from_sim no)')
    lines.append('      (in_bom yes)')
    lines.append('      (on_board yes)')
    ref_y = H / 2 + 5.08
    val_y = -H / 2 - 5.08
    lines.append(f'      (property "Reference" "U" (at 0 {ref_y:.2f} 0) (effects (font (size 1.27 1.27))))')
    lines.append(f'      (property "Value" "{esc(sym_name)}" (at 0 {val_y:.2f} 0) (effects (font (size 1.27 1.27))))')
    lines.append('      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    lines.append('      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    lines.append('      (property "Description" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    lines.append(f'      (symbol "{sym_name}_0_1"')
    lines.append(f'        (rectangle (start {-W/2:.2f} {-H/2:.2f}) (end {W/2:.2f} {H/2:.2f})')
    lines.append('          (stroke (width 0.254) (type default)) (fill (type background)))')
    lines.append('      )')
    lines.append(f'      (symbol "{sym_name}_1_1"')
    for num, name in pins:
        x, y, side = meta[num]
        angle = {"L": 0, "R": 180, "T": 270, "B": 90}[side]
        lines.append(f'        (pin passive line (at {x:.2f} {y:.2f} {angle}) (length 2.54)')
        lines.append(f'          (name "{esc(name)}" (effects (font (size 1.0 1.0))))')
        lines.append(f'          (number "{esc(num)}" (effects (font (size 1.0 1.0)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), (W, H, meta)


def build_symbols():
    symbols = {}
    for sym_name, pins in dd.PIN_DEFS.items():
        hide = sym_name in ("R", "C", "L", "D", "LED", "FUSE", "NTC")
        entry, layout = make_symbol_lib_entry(sym_name, pins, hide)
        symbols[sym_name] = (entry, layout)
    return symbols


def write_symbol_lib(symbols):
    lines = []
    lines.append('(kicad_symbol_lib')
    lines.append('  (version 20241209)')
    lines.append('  (generator "kicad_symbol_editor")')
    lines.append('  (generator_version "9.0")')
    for sym_name, (entry, layout) in symbols.items():
        # remove tactical: prefix and adjust indentation
        e = entry.replace('(symbol "tactical:', '(symbol "')
        lines.append(e)
    lines.append(')')
    (OUT / "tactical.kicad_sym").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_net_lookup():
    pin_net = {}
    for n, plist in dd.NETS.items():
        for p in plist:
            r, pin = p.split(".", 1)
            pin_net[(r, pin)] = n
    return pin_net


def generate_schematic(symbols):
    pin_net = build_net_lookup()
    comps_by_block = {}
    for c in dd.COMPONENTS:
        comps_by_block.setdefault(c["block"], []).append(c)

    # Sort blocks by declared order
    block_order = ["CHG", "USB", "BUCK", "LASER", "LED", "BATT", "MCU"]
    placed = {}

    for block in block_order:
        title, col, row, colspan, rowspan = BLOCKS[block]
        rx = MARGIN + col * REG_W
        ry = MARGIN + row * REG_H
        rw = REG_W * colspan
        rh = REG_H * rowspan
        # pack components in shelf layout
        x = rx + 8.0
        y = ry + 20.0
        row_h = 0.0
        for c in comps_by_block.get(block, []):
            pins = dd.PIN_DEFS[c["symbol"]]
            W, H, meta = symbols[c["symbol"]][1]
            has_top_bottom = any(side in ("T", "B") for _, _, side in meta.values())
            label_reserve = 18.0
            cell_w = W + 2 * (2.54 + label_reserve)
            cell_h = H + 2 * (2.54 + (label_reserve if has_top_bottom else 0)) + 6.0
            if x + cell_w > rx + rw - 4:
                x = rx + 8.0
                y += row_h
                row_h = 0.0
            cx = snap(x + cell_w / 2)
            cy = snap(y + cell_h / 2)
            placed[c["ref"]] = (cx, cy)
            x += cell_w
            row_h = max(row_h, cell_h)

    lines = []
    lines.append('(kicad_sch')
    lines.append('  (version 20250114)')
    lines.append('  (generator "eeschema")')
    lines.append('  (generator_version "9.0")')
    lines.append(f'  (uuid "{ROOT_UUID}")')
    lines.append('  (paper "A0")')
    lines.append('  (title_block')
    lines.append('    (title "Tactical Light + Laser PCB")')
    lines.append('    (date "2026-12-25")')
    lines.append('    (rev "1.0")')
    lines.append('    (company "Custom prototype")')
    lines.append('    (comment 1 "2S LiPo 7.4V | 10W 3V LED + 520nm 5mW laser")')
    lines.append('    (comment 2 "STM32G071RBT6 | BQ25798 | LM3409 | USB-C PD 9V")')
    lines.append('    (comment 3 "Board: 40 x 62 mm, 4-layer, double-sided SMT")')
    lines.append('  )')
    lines.append('  (lib_symbols')
    for sym_name, (entry, layout) in symbols.items():
        lines.append(entry)
    lines.append('  )')

    # Block titles / notes
    for block in block_order:
        title, col, row, colspan, rowspan = BLOCKS[block]
        rx = MARGIN + col * REG_W
        ry = MARGIN + row * REG_H
        lines.append(f'  (text "{esc(title)}" (exclude_from_sim no) (at {rx+4:.2f} {ry+12:.2f} 0)')
        lines.append('    (effects (font (size 4 4) (thickness 0.8) bold) (justify left bottom))')
        lines.append(f'    (uuid "{uuid.uuid4()}"))')

    notes = [
        "NOTES:",
        "1. 2S LiPo 7.4V (6.0-8.4V), 3-wire pack B+/BM/B- (midpoint required).",
        "2. Charger: BQ25798, I2C 0x6B, 9V/2A USB-C PD, 2S 8.4V, charge current 1.5-2A adjustable.",
        "3. LED: SST-40 3V 3A on external MCPCB, 4-wire harness (LED+/LED-/NTC/NTC-GND).",
        "4. Laser: 520nm 5mW Class 3R module, 5V default (JP1 1-2), 3-wire compatible.",
        "5. Button: single click = light on/off, double click = 10Hz strobe, long press = laser on/off.",
        "6. Housing: 1M//1nF to GND (CHASSIS net, mounting holes H1-H4).",
        "7. STM32G071 has no USB device peripheral: U8 CH340N bridges USB-C D+/D- to USART1 PA9/PA10.",
        "8. Firmware update: BOOT0 (TP2) high + reset -> STM32 ROM UART bootloader; SWD header J6 for debug.",
        "9. NC pins are explicitly marked with no-connect flags.",
        "10. See docs/design-spec.md for full pin map, BOM and firmware behavior.",
    ]
    nx = MARGIN + 2 * REG_W + 8
    ny = MARGIN + 2 * REG_H + 24
    for i, t in enumerate(notes):
        lines.append(f'  (text "{esc(t)}" (exclude_from_sim no) (at {nx:.2f} {ny + i*7:.2f} 0)')
        lines.append('    (effects (font (size 2.2 2.2)) (justify left bottom))')
        lines.append(f'    (uuid "{uuid.uuid4()}"))')

    # Symbol instances, wires, labels, no-connects
    for c in dd.COMPONENTS:
        ref = c["ref"]
        sym_name = c["symbol"]
        pins = dd.PIN_DEFS[sym_name]
        W, H, meta = symbols[sym_name][1]
        cx, cy = placed[ref]
        lines.append(f'  (symbol (lib_id "tactical:{sym_name}") (at {cx:.2f} {cy:.2f} 0) (unit 1)')
        lines.append('    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{uuid.uuid4()}")')
        ref_y = cy - (H / 2 + 5.08)
        val_y = cy + (H / 2 + 5.08)
        lines.append(f'    (property "Reference" "{ref}" (at {cx:.2f} {ref_y:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{esc(c["value"])}" (at {cx:.2f} {val_y:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{esc(c["footprint"])}" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        lines.append(f'    (property "Datasheet" "" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        lines.append(f'    (property "Description" "{esc(c["desc"])}" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        for num, name in pins:
            lines.append(f'    (pin "{esc(num)}" (uuid "{uuid.uuid4()}"))')
        lines.append(f'    (instances (project "{PROJECT}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))')
        lines.append('  )')

        # wires + labels / no-connects
        for num, name in pins:
            px, py, side = meta[num]
            gx = cx + px
            gy = cy - py  # schematic Y is inverted vs library Y
            net = pin_net.get((ref, num))
            if net is None:
                lines.append(f'  (no_connect (at {gx:.2f} {gy:.2f}) (uuid "{uuid.uuid4()}"))')
                continue
            if side == "L":
                ex, ey = gx - 2.54, gy
                lang, just = 0, "right bottom"
            elif side == "R":
                ex, ey = gx + 2.54, gy
                lang, just = 0, "left bottom"
            elif side == "T":
                ex, ey = gx, gy - 2.54
                lang, just = 90, "left bottom"
            else:  # B
                ex, ey = gx, gy + 2.54
                lang, just = 270, "left bottom"
            lines.append(f'  (wire (pts (xy {gx:.2f} {gy:.2f}) (xy {ex:.2f} {ey:.2f}))')
            lines.append('    (stroke (width 0) (type default))')
            lines.append(f'    (uuid "{uuid.uuid4()}"))')
            lines.append(f'  (label "{esc(net)}" (at {ex:.2f} {ey:.2f} {lang})')
            lines.append(f'    (effects (font (size 1.27 1.27)) (justify {just}))')
            lines.append(f'    (uuid "{uuid.uuid4()}"))')

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    (OUT / f"{PROJECT}.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_sym_lib_table():
    txt = """(sym_lib_table
  (version 7)
  (lib (name "tactical")(type "KiCad")(uri "${KIPRJMOD}/tactical.kicad_sym")(options "")(descr "Project symbols"))
)
"""
    (OUT / "sym-lib-table").write_text(txt, encoding="utf-8")


def write_project():
    # Minimal KiCad 9 project file.  KiCad will fill in defaults on first save.
    proj = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.05,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "copper_text_thickness": 0.3,
                    "other_line_width": 0.15,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                    "silk_text_thickness": 0.15,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_via_diameter": 0.45,
                    "min_via_annular_width": 0.1,
                    "min_through_hole_diameter": 0.3,
                },
            },
            "layer_presets": [],
            "viewports": [],
        },
        "meta": {"filename": f"{PROJECT}.kicad_pro", "version": 1},
        "schematic": {
            "legacy_lib_dir": "",
            "legacy_lib_list": [],
        },
        "sheets": [[ROOT_UUID, ""]],
        "text_variables": {},
    }
    (OUT / f"{PROJECT}.kicad_pro").write_text(json.dumps(proj, indent=2), encoding="utf-8")


def write_bom():
    rows = []
    for c in dd.COMPONENTS:
        rows.append({
            "Reference": c["ref"],
            "Value": c["value"],
            "Footprint": c["footprint"],
            "LCSC": c["lcsc"],
            "Description": c["desc"],
        })
    with open(PROD / "bom.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["Reference", "Value", "Footprint", "LCSC", "Description"])
        w.writeheader()
        w.writerows(rows)


def main():
    dd.validate()
    symbols = build_symbols()
    write_symbol_lib(symbols)
    generate_schematic(symbols)
    write_sym_lib_table()
    write_project()
    write_bom()
    print(f"wrote {OUT / (PROJECT + '.kicad_sch')}")
    print(f"symbols={len(symbols)} components={len(dd.COMPONENTS)} nets={len(dd.NETS)}")


if __name__ == "__main__":
    main()
