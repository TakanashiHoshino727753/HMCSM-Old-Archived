#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate KiCad 9 PCB: 40 x 62 mm, 4-layer, placed components, netclasses.

Routing is done separately by FreeRouting (see route.sh).
"""
from __future__ import annotations
import math
import os
import sys
from pathlib import Path

import pcbnew

import design_data as dd

ROOT = Path(__file__).resolve().parent.parent
KICAD = ROOT / "hardware" / "kicad"
BOARD_W, BOARD_H = 40.0, 62.0
PCB_PATH = KICAD / "tactical-light.kicad_pcb"

# Explicit placement for major components: ref -> (x, y, rotation_deg)
MAJOR = {
    # USB / charger top
    "J4": (11.5, 3.0, 0),
    "F2": (21.5, 4.0, 0),
    "D4": (30.0, 3.0, 0),
    "U7": (19.0, 8.0, 0),
    "D2": (9.5, 9.5, 0),
    "D3": (13.0, 9.5, 0),
    "U1": (13.5, 14.5, 0),
    "L1": (21.5, 14.5, 0),
    # bucks
    "U3": (28.5, 11.5, 0),
    "L2": (35.5, 10.5, 0),
    "U4": (28.0, 20.0, 0),
    "L3": (35.5, 18.5, 0),
    # battery / protection left
    "J1": (3.5, 20.0, 90),
    "U2": (11.0, 21.0, 0),
    "Q1": (11.5, 25.0, 0),
    "Q5": (7.0, 29.5, 0),
    "Q6": (11.0, 29.5, 0),
    "Q7": (9.0, 33.2, 0),
    "R39": (15.5, 28.5, 0),
    "R41": (14.0, 32.5, 0),
    # MCU
    "U6": (18.5, 42.0, 0),
    # LED driver
    "U5": (21.5, 28.0, 0),
    "Q4": (30.0, 30.0, 0),
    "D1": (34.0, 37.0, 0),
    "L4": (30.0, 45.5, 0),
    "J3": (37.7, 24.0, 270),
    # laser
    "J2": (37.7, 51.0, 270),
    "JP1": (24.5, 55.5, 0),
    "Q2": (29.0, 55.5, 0),
    "Q3": (33.5, 54.6, 0),
    # UI / connectors bottom
    "J5": (3.4, 46.0, 270),
    "J6": (2.5, 27.0, 0),
    "SW1": (17.0, 58.5, 0),
    "LED1": (23.2, 59.5, 0),
    "LED2": (26.4, 59.5, 0),
    "LED3": (29.6, 59.5, 0),
    "LED4": (32.8, 59.5, 0),
    # mounting holes
    "H1": (3.0, 3.0, 0),
    "H2": (37.0, 3.0, 0),
    "H3": (37.0, 59.0, 0),
    "H4": (3.0, 59.0, 0),
}

BOTTOM_EXPLICIT = {
    "TP1": (10.0, 51.5),
    "TP2": (12.6, 51.5),
    "TP3": (15.2, 51.5),
    "TP4": (17.8, 51.5),
    "TP5": (20.4, 51.5),
    "TP6": (23.0, 51.5),
    "TP7": (25.6, 51.5),
    "U8": (24.5, 7.5),
}

BLOCK_ANCHOR = {
    "CHG": (16.0, 14.0),
    "USB": (18.0, 8.0),
    "BUCK": (32.0, 15.0),
    "BATT": (11.0, 28.0),
    "LED": (27.0, 32.0),
    "LASER": (29.0, 52.0),
    "MCU": (17.0, 42.0),
}

POWER_WIDE = {
    "GND", "SYS_7V4", "VBAT_P", "VBAT_RAW", "BAT_N_RAW", "BM", "PMID",
    "SW1_NODE", "SW2_NODE", "LED_P", "LED_SW", "LED_PFET_SRC",
    "USB_VBUS_CONN", "USB_VBUS", "LASER_VCC", "LASER_VIN", "3V3", "5V",
}


def mm(v):
    return pcbnew.FromMM(v)


def load_fp(fp_str):
    lib, name = fp_str.split(":", 1)
    if lib == "tactical":
        path = str(KICAD / "tactical.pretty")
    else:
        path = f"/usr/share/kicad/footprints/{lib}.pretty"
    f = pcbnew.FootprintLoad(path, name)
    if f is None:
        raise SystemExit(f"footprint not found: {fp_str}")
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def bbox_mm(f):
    bb = f.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
            pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))


def overlaps(a, b, clr=0.0):
    return not (a[2] + clr <= b[0] or b[2] + clr <= a[0] or
                a[3] + clr <= b[1] or b[3] + clr <= a[1])


def main():
    dd.validate()
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)

    # ---- design settings ----
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.10)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_MinThroughDrill = mm(0.20)
    ds.m_ViasMinAnnularWidth = mm(0.10)
    ds.m_HoleClearance = mm(0.20)
    ds.m_CopperEdgeClearance = mm(0.05)

    # ---- netclasses ----
    ns = ds.m_NetSettings
    ns.ClearNetclasses()
    default = pcbnew.NETCLASS("Default")
    default.SetTrackWidth(mm(0.15))
    default.SetClearance(mm(0.10))
    default.SetViaDiameter(mm(0.45))
    default.SetViaDrill(mm(0.20))
    ns.SetDefaultNetclass(default)

    power = pcbnew.NETCLASS("Power")
    power.SetTrackWidth(mm(0.35))
    power.SetClearance(mm(0.15))
    power.SetViaDiameter(mm(0.60))
    power.SetViaDrill(mm(0.30))
    ns.SetNetclass("Power", power)

    wide = pcbnew.NETCLASS("PowerWide")
    wide.SetTrackWidth(mm(0.50))
    wide.SetClearance(mm(0.18))
    wide.SetViaDiameter(mm(0.75))
    wide.SetViaDrill(mm(0.35))
    ns.SetNetclass("PowerWide", wide)

    # ---- nets ----
    net_items = {}
    for name in dd.NETS:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        net_items[name] = ni
    for name in POWER_WIDE:
        if name in net_items:
            ns.SetNetclassPatternAssignment(name, "PowerWide")
    # remaining power-ish nets to Power class
    for name in dd.NETS:
        if name not in POWER_WIDE and name not in ("GND",):
            if any(k in name for k in ("SYS", "VBAT", "BAT", "BM", "LED_", "USB_VBUS", "PMID",
                                       "SW1_", "SW2_", "LASER_", "3V3", "5V", "CHASSIS")):
                ns.SetNetclassPatternAssignment(name, "Power")
    ns.RecomputeEffectiveNetclasses()

    # ---- build footprint map ----
    pin_net = {}
    for n, plist in dd.NETS.items():
        for p in plist:
            r, pin = p.split(".", 1)
            pin_net[(r, pin)] = n

    fps = {}
    placed_rects = []

    def place_component(c, x, y, rot=0):
        f = load_fp(c["footprint"])
        f.SetReference(c["ref"])
        f.SetValue(c["value"])
        f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        if rot:
            f.SetOrientationDegrees(rot)
        if (c["symbol"] in ("R", "C", "L", "D", "LED", "FUSE", "NTC", "TESTPOINT")
                or c["ref"].startswith(("Q", "H"))
                or c["ref"] in ("J1", "J2", "J3", "J5")):
            f.Reference().SetVisible(False)
        board.Add(f)
        # assign nets
        for pad in f.Pads():
            pn = pad.GetName()
            net = pin_net.get((c["ref"], pn))
            if net:
                pad.SetNet(net_items[net])
        fps[c["ref"]] = f
        return f

    # Place major components first
    comp_by_ref = {c["ref"]: c for c in dd.COMPONENTS}
    for ref, (x, y, rot) in MAJOR.items():
        c = comp_by_ref[ref]
        f = place_component(c, x, y, rot)
        placed_rects.append(bbox_mm(f))

    # keepouts: board edge margin and mounting holes
    edge_margin = 1.2
    hole_keepouts = []
    for ref in ("H1", "H2", "H3", "H4"):
        bb = bbox_mm(fps[ref])
        cx = (bb[0] + bb[2]) / 2
        cy = (bb[1] + bb[3]) / 2
        r = 3.3
        hole_keepouts.append((cx - r, cy - r, cx + r, cy + r))

    # Bottom-side keepouts: through-hole connectors, mounting holes, tall power parts.
    bottom_keepouts = []
    for ref in ("J1", "J2", "J3", "J4", "J5", "J6", "H1", "H2", "H3", "H4",
                "L1", "L2", "L3", "L4", "Q4", "D1", "SW1"):
        if ref in fps:
            bottom_keepouts.append(bbox_mm(fps[ref]))
    bottom_keepouts.extend(hole_keepouts)

    # Auto-place remaining components on the BOTTOM side near their block anchor.
    bottom_rects = []
    # Explicit bottom-side test points first
    for ref, (x, y) in BOTTOM_EXPLICIT.items():
        c = comp_by_ref[ref]
        f = place_component(c, x, y, 0)
        f.SetLayerAndFlip(pcbnew.B_Cu)
        f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        r = bbox_mm(f)
        bottom_rects.append(r)
        bottom_keepouts.append(r)

    remaining = [c for c in dd.COMPONENTS if c["ref"] not in MAJOR and c["ref"] not in BOTTOM_EXPLICIT]
    remaining.sort(key=lambda c: (0 if c["symbol"] in ("R", "C", "L", "D", "LED", "FUSE", "NTC") else 1, c["ref"]))
    print("bottom explicit rects:", [(round(r[0],1),round(r[1],1),round(r[2],1),round(r[3],1)) for r in bottom_rects])
    print("bottom keepouts:", len(bottom_keepouts), "remaining:", len(remaining))

    def is_free_bottom(rect):
        if rect[0] < edge_margin or rect[1] < edge_margin or rect[2] > BOARD_W - edge_margin or rect[3] > BOARD_H - edge_margin:
            return False
        for r in bottom_keepouts:
            if overlaps(rect, r, 0.10):
                return False
        for r in bottom_rects:
            if overlaps(rect, r, 0.20):
                return False
        return True

    for c in remaining:
        ax, ay = BLOCK_ANCHOR[c["block"]]
        f = load_fp(c["footprint"])
        bb = bbox_mm(f)
        w = bb[2] - bb[0]
        h = bb[3] - bb[1]
        if c["ref"] in ("R7", "C1", "R1"):
            pass
        best = None
        step = 0.5
        max_r = 45.0
        r = 0.0
        while r <= max_r and best is None:
            n = max(8, int(2 * math.pi * r / step))
            for k in range(n):
                ang = 2 * math.pi * k / n
                cx = ax + r * math.cos(ang)
                cy = ay + r * math.sin(ang)
                rect = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if is_free_bottom(rect):
                    best = (cx, cy, rect)
                    break
            r += step
        if best is None:
            raise SystemExit(f"no room on bottom for {c['ref']} ({c['value']})")
        cx, cy, rect = best
        cx = round(cx * 4) / 4
        cy = round(cy * 4) / 4
        rect = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        f2 = place_component(c, cx, cy, 0)
        f2.SetLayerAndFlip(pcbnew.B_Cu)
        f2.SetPosition(pcbnew.VECTOR2I(mm(cx), mm(cy)))
        bottom_rects.append(rect)

    # ---- board outline ----
    def line(x1, y1, x2, y2):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.05))
        board.Add(seg)

    line(0, 0, BOARD_W, 0)
    line(BOARD_W, 0, BOARD_W, BOARD_H)
    line(BOARD_W, BOARD_H, 0, BOARD_H)
    line(0, BOARD_H, 0, 0)

    # ---- save ----
    pcbnew.SaveBoard(str(PCB_PATH), board)
    print(f"placed {len(fps)} footprints, board {BOARD_W}x{BOARD_H} mm")
    print(f"saved {PCB_PATH}")

    # report bounding box usage and any major overlaps
    for i, a in enumerate(placed_rects):
        for b in placed_rects[i + 1:]:
            if overlaps(a, b, 0.0):
                # find refs by matching bbox
                ra = next((r for r, f in fps.items() if bbox_mm(f) == a), "?")
                rb = next((r for r, f in fps.items() if bbox_mm(f) == b), "?")
                print(f"OVERLAP: {ra} <-> {rb}")


if __name__ == "__main__":
    main()
