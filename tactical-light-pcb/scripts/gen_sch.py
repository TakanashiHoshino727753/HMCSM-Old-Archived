#!/usr/bin/env python3
"""Generate the simplified symbol library, KiCad 9 schematic and BOM.

The schematic is intentionally drawn in a label-per-pin style: every used pin
gets a short wire and a global label carrying the net name.  This keeps the
generated schematic easy to audit and gives a clean ERC result.
"""

from __future__ import annotations

import csv
import json
import os
import sys
import uuid
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(__file__))
import design_data as dd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH_PATH = os.path.join(ROOT, "hardware", "tactical-light.kicad_sch")
SYM_PATH = os.path.join(ROOT, "hardware", "tactical.kicad_sym")
SYM_TABLE = os.path.join(ROOT, "hardware", "sym-lib-table")
PRO_PATH = os.path.join(ROOT, "hardware", "tactical-light.kicad_pro")
BOM_PATH = os.path.join(ROOT, "hardware", "production", "bom.csv")

PIN_SPACING = 2.54
PIN_LENGTH = 2.54
BODY_MARGIN = 5.08
LABEL_STUB = 7.62
CELL_W = 92.0
PAGE_W = 1189.0  # A0 landscape
PAGE_H = 841.0


def sym_key(comp):
    ref = comp["ref"]
    value = comp["value"]
    if ref == "U1":
        return "MCU_G0B1"
    if ref == "U2":
        return "BQ25798"
    if ref == "U3":
        return "LM3409"
    if ref in ("U4", "U5"):
        return "TPS562201"
    if ref == "U6":
        return "HY2120"
    if ref == "U7":
        return "8205A"
    if ref == "U8":
        return "USBLC6"
    if ref == "U9":
        return "TCPP01"
    if ref == "T1":
        return "AO3400"
    if ref == "Q1":
        return "AOD4185"
    if ref in ("Q2", "Q4", "Q6"):
        return "AO3401"
    if ref in ("Q3", "Q5", "Q7"):
        return "2N7002"
    if ref.startswith("D"):
        return "DIODE"
    if ref.startswith("L"):
        return "INDUCTOR"
    if ref.startswith("LED"):
        return "LED"
    if ref.startswith("R"):
        return "RESISTOR"
    if ref.startswith("C"):
        return "CAPACITOR"
    if ref == "J1":
        return "CONN4"
    if ref in ("J2", "J3"):
        return "CONN3"
    if ref == "J4":
        return "USBC"
    if ref == "J5":
        return "SWD6"
    if ref == "J6":
        return "JACK2"
    if ref == "JP1":
        return "HDR3"
    if ref == "JP2":
        return "HDR2"
    if ref.startswith("H"):
        return "HOLE"
    raise ValueError(f"no symbol mapping for {ref} ({value})")


# Symbols are built from the first component of each type.
def build_symbol_table():
    table = OrderedDict()
    for comp in dd.COMPONENTS:
        key = sym_key(comp)
        if key in table:
            continue
        pins = list(comp["pins"].keys())
        names = comp["pin_names"] or {p: p for p in pins}
        table[key] = {
            "key": key,
            "pins": pins,
            "names": names,
            "hide_names": key in ("RESISTOR", "CAPACITOR", "INDUCTOR"),
            "description": comp.get("note", ""),
        }
    return table


SYMBOLS = build_symbol_table()


def symbol_geometry(sym):
    pins = sym["pins"]
    n = len(pins)
    left_n = (n + 1) // 2
    right_n = n - left_n
    max_n = max(left_n, right_n, 1)
    if n <= 1:
        width = 10.16
    elif n == 2:
        width = 20.32
    else:
        width = 30.48
    height = max_n * PIN_SPACING + BODY_MARGIN
    pin_x = width / 2.0 + PIN_LENGTH
    left = []
    right = []
    for i in range(left_n):
        y = ((left_n - 1) * PIN_SPACING) / 2.0 - i * PIN_SPACING
        left.append((pins[i], -pin_x, y, 0))
    for j in range(right_n):
        y = ((right_n - 1) * PIN_SPACING) / 2.0 - j * PIN_SPACING
        right.append((pins[left_n + j], pin_x, y, 180))
    return {
        "width": width,
        "height": height,
        "left": left,
        "right": right,
        "pins": left + right,
    }


def esc(s):
    return str(s).replace("\\", "\\\\").replace('"', '\\"')


def fmt(x):
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def symbol_sexpr(sym, lib_prefix=""):
    """Return a KiCad symbol definition. lib_prefix adds 'tactical:'."""
    name = f"{lib_prefix}{sym['key']}"
    g = symbol_geometry(sym)
    w, h = g["width"], g["height"]
    out = []
    out.append(f'\t(symbol "{esc(name)}"')
    hide = " (hide yes)" if sym["hide_names"] else ""
    out.append(f'\t\t(pin_names (offset 0.508){hide})')
    out.append('\t\t(exclude_from_sim no)')
    out.append('\t\t(in_bom yes)')
    out.append('\t\t(on_board yes)')
    out.append(f'\t\t(property "Reference" "U" (at 0 {fmt(h/2+2.54)} 0)')
    out.append('\t\t\t(effects (font (size 1.27 1.27)) (justify left))')
    out.append('\t\t)')
    out.append(f'\t\t(property "Value" "{esc(sym["key"])}" (at 0 {fmt(-h/2-2.54)} 0)')
    out.append('\t\t\t(effects (font (size 1.27 1.27)) (justify left))')
    out.append('\t\t)')
    out.append('\t\t(property "Footprint" "" (at 0 0 0)')
    out.append('\t\t\t(effects (font (size 1.27 1.27)) (hide yes))')
    out.append('\t\t)')
    out.append('\t\t(property "Datasheet" "" (at 0 0 0)')
    out.append('\t\t\t(effects (font (size 1.27 1.27)) (hide yes))')
    out.append('\t\t)')
    out.append('\t\t(property "Description" "" (at 0 0 0)')
    out.append('\t\t\t(effects (font (size 1.27 1.27)) (hide yes))')
    out.append('\t\t)')
    out.append(f'\t\t(symbol "{esc(sym["key"])}_0_1"')
    out.append('\t\t\t(rectangle')
    out.append(f'\t\t\t\t(start {fmt(-w/2)} {fmt(h/2)})')
    out.append(f'\t\t\t\t(end {fmt(w/2)} {fmt(-h/2)})')
    out.append('\t\t\t\t(stroke (width 0.254) (type default))')
    out.append('\t\t\t\t(fill (type background))')
    out.append('\t\t\t)')
    out.append('\t\t)')
    out.append(f'\t\t(symbol "{esc(sym["key"])}_1_1"')
    for num, x, y, angle in g["pins"]:
        pname = sym["names"].get(num, str(num))
        out.append('\t\t\t(pin passive line')
        out.append(f'\t\t\t\t(at {fmt(x)} {fmt(y)} {angle})')
        out.append(f'\t\t\t\t(length {fmt(PIN_LENGTH)})')
        out.append(f'\t\t\t\t(name "{esc(pname)}" (effects (font (size 1.27 1.27))))')
        out.append(f'\t\t\t\t(number "{esc(num)}" (effects (font (size 1.27 1.27))))')
        out.append('\t\t\t)')
    out.append('\t\t)')
    out.append('\t)')
    return "\n".join(out)


def gen_symbol_lib():
    out = []
    out.append("(kicad_symbol_lib")
    out.append('\t(version 20241209)')
    out.append('\t(generator "tactical")')
    out.append('\t(generator_version "1.0")')
    for sym in SYMBOLS.values():
        out.append(symbol_sexpr(sym))
    out.append(")")
    with open(SYM_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def uuid_str():
    return str(uuid.uuid4())


def place_components():
    """Shelf-pack symbols on an A0 sheet. Returns list of placements."""
    placements = []
    x = 25.4
    y = 25.4
    row_h = 0.0
    for comp in dd.COMPONENTS:
        sym = SYMBOLS[sym_key(comp)]
        g = symbol_geometry(sym)
        h = g["height"]
        if x + CELL_W > PAGE_W - 20.0:
            x = 25.4
            y += row_h + 18.0
            row_h = 0.0
        cy = round((y + h / 2.0 + 6.0) / 1.27) * 1.27
        cx = round((x + CELL_W / 2.0) / 1.27) * 1.27
        placements.append({
            "comp": comp,
            "sym": sym,
            "g": g,
            "x": cx,
            "y": cy,
            "h": h,
        })
        row_h = max(row_h, h + 12.0)
        x += CELL_W
    return placements


def gen_schematic():
    placements = place_components()
    root_uuid = uuid_str()
    out = []
    out.append("(kicad_sch")
    out.append('\t(version 20250114)')
    out.append('\t(generator "eeschema")')
    out.append('\t(generator_version "9.0")')
    out.append(f'\t(uuid "{root_uuid}")')
    out.append('\t(paper "A0")')
    out.append('\t(title_block')
    out.append('\t\t(title "Tactical Light Controller")')
    out.append('\t\t(date "2026-12-26")')
    out.append('\t\t(rev "2.0")')
    out.append('\t\t(company "Tactical Light Project")')
    out.append('\t\t(comment 1 "STM32G0B1RBT6, USB-C PD, 6-layer PCB")')
    out.append('\t)')
    out.append('\t(lib_symbols')
    for sym in SYMBOLS.values():
        out.append(symbol_sexpr(sym, "tactical:"))
    out.append('\t)')

    for p in placements:
        comp = p["comp"]
        sym = p["sym"]
        g = p["g"]
        cx, cy = p["x"], p["y"]
        h = g["height"]
        out.append('\t(symbol')
        out.append(f'\t\t(lib_id "tactical:{esc(sym["key"])}")')
        out.append(f'\t\t(at {fmt(cx)} {fmt(cy)} 0)')
        out.append('\t\t(unit 1)')
        out.append('\t\t(exclude_from_sim no)')
        out.append('\t\t(in_bom yes)')
        out.append('\t\t(on_board yes)')
        out.append('\t\t(dnp no)')
        out.append(f'\t\t(uuid "{uuid_str()}")')
        out.append(f'\t\t(property "Reference" "{esc(comp["ref"])}" (at {fmt(cx)} {fmt(cy-h/2-2.54)} 0)')
        out.append('\t\t\t(effects (font (size 1.27 1.27)) (justify left))')
        out.append('\t\t)')
        out.append(f'\t\t(property "Value" "{esc(comp["value"])}" (at {fmt(cx)} {fmt(cy+h/2+2.54)} 0)')
        out.append('\t\t\t(effects (font (size 1.27 1.27)) (justify left))')
        out.append('\t\t)')
        out.append(f'\t\t(property "Footprint" "{esc(comp["footprint"])}" (at {fmt(cx)} {fmt(cy)} 0)')
        out.append('\t\t\t(effects (font (size 1.27 1.27)) (hide yes))')
        out.append('\t\t)')
        out.append(f'\t\t(property "Datasheet" "" (at {fmt(cx)} {fmt(cy)} 0)')
        out.append('\t\t\t(effects (font (size 1.27 1.27)) (hide yes))')
        out.append('\t\t)')
        out.append(f'\t\t(property "MPN" "{esc(comp["mpn"])}" (at {fmt(cx)} {fmt(cy)} 0)')
        out.append('\t\t\t(effects (font (size 1.27 1.27)) (hide yes))')
        out.append('\t\t)')
        out.append(f'\t\t(property "LCSC" "{esc(comp["lcsc"])}" (at {fmt(cx)} {fmt(cy)} 0)')
        out.append('\t\t\t(effects (font (size 1.27 1.27)) (hide yes))')
        out.append('\t\t)')
        for num, _px, _py, _ang in g["pins"]:
            out.append(f'\t\t(pin "{esc(num)}" (uuid "{uuid_str()}"))')
        out.append('\t\t(instances')
        out.append('\t\t\t(project "tactical-light"')
        out.append(f'\t\t\t\t(path "/{root_uuid}"')
        out.append(f'\t\t\t\t\t(reference "{esc(comp["ref"])}")')
        out.append('\t\t\t\t\t(unit 1)')
        out.append('\t\t\t\t)')
        out.append('\t\t\t)')
        out.append('\t\t)')
        out.append('\t)')

        # Wires, labels and no-connects
        for num, px, py, ang in g["pins"]:
            ax = cx + px
            ay = cy - py  # symbol y-up -> sheet y-down
            net = comp["pins"].get(str(num))
            if net is None:
                out.append(f'\t(no_connect (at {fmt(ax)} {fmt(ay)}) (uuid "{uuid_str()}"))')
                continue
            if px < 0:
                ex = ax - LABEL_STUB
                out.append(f'\t(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(ex)} {fmt(ay)}))')
                out.append('\t\t(stroke (width 0) (type default))')
                out.append(f'\t\t(uuid "{uuid_str()}")')
                out.append('\t)')
                out.append(f'\t(label "{esc(net)}" (at {fmt(ex)} {fmt(ay)} 180)')
                out.append('\t\t(effects (font (size 1.27 1.27)) (justify right bottom))')
                out.append(f'\t\t(uuid "{uuid_str()}")')
                out.append('\t)')
            else:
                ex = ax + LABEL_STUB
                out.append(f'\t(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(ex)} {fmt(ay)}))')
                out.append('\t\t(stroke (width 0) (type default))')
                out.append(f'\t\t(uuid "{uuid_str()}")')
                out.append('\t)')
                out.append(f'\t(label "{esc(net)}" (at {fmt(ex)} {fmt(ay)} 0)')
                out.append('\t\t(effects (font (size 1.27 1.27)) (justify left bottom))')
                out.append(f'\t\t(uuid "{uuid_str()}")')
                out.append('\t)')

    out.append('\t(sheet_instances')
    out.append('\t\t(path "/" (page "1"))')
    out.append('\t)')
    out.append(")")
    with open(SCH_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def gen_sym_table():
    with open(SYM_TABLE, "w", encoding="utf-8") as f:
        f.write("(sym_lib_table\n")
        f.write('\t(version 7)\n')
        f.write('\t(lib (name "tactical") (type "KiCad") (uri "${KIPRJMOD}/tactical.kicad_sym") (options "") (descr "Project symbols"))\n')
        f.write(")\n")


def gen_project():
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.05,
                    "copper_line_width": 0.2,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.05,
                    "min_hole_clearance": 0.15,
                    "min_hole_to_hole": 0.2,
                    "min_through_hole_diameter": 0.2,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.45,
                },
            },
        },
        "meta": {"filename": "tactical-light.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.15,
                    "track_width": 0.2,
                    "via_diameter": 0.45,
                    "via_drill": 0.2,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "diff_pair_gap": 0.2,
                    "diff_pair_width": 0.2,
                    "wire_width": 6,
                    "bus_width": 12,
                },
                {
                    "name": "Power",
                    "clearance": 0.15,
                    "track_width": 0.6,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "diff_pair_gap": 0.2,
                    "diff_pair_width": 0.2,
                    "wire_width": 6,
                    "bus_width": 12,
                },
                {
                    "name": "PowerWide",
                    "clearance": 0.15,
                    "track_width": 1.2,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "diff_pair_gap": 0.2,
                    "diff_pair_width": 0.2,
                    "wire_width": 6,
                    "bus_width": 12,
                },
            ],
            "meta": {"version": 3},
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
    }
    with open(PRO_PATH, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)
        f.write("\n")


def gen_bom():
    os.makedirs(os.path.dirname(BOM_PATH), exist_ok=True)
    with open(BOM_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Reference", "Value", "Footprint", "MPN", "LCSC", "Note"])
        for comp in dd.COMPONENTS:
            w.writerow([comp["ref"], comp["value"], comp["footprint"], comp["mpn"], comp["lcsc"], comp["note"]])


def main():
    errs, _ = dd.validate()
    if errs:
        raise SystemExit("\n".join(errs))
    gen_symbol_lib()
    gen_sym_table()
    gen_project()
    gen_schematic()
    gen_bom()
    print(f"wrote {SYM_PATH}")
    print(f"wrote {SCH_PATH}")
    print(f"wrote {BOM_PATH}")


if __name__ == "__main__":
    main()
