#!/usr/bin/python3
"""Generate the 6-layer KiCad PCB with placed footprints and nets.

Routing is done afterwards by FreeRouting; this script only produces a clean
placed board (plus a DSN export) so the router sees the intended stack-up.
"""

from __future__ import annotations

import os
import sys
import math

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_data as dd  # noqa: E402

PCB_PATH = os.path.join(ROOT, "hardware", "tactical-light.kicad_pcb")
DSN_PATH = os.path.join(ROOT, "hardware", "production", "tactical-light.dsn")

KICAD_FP = "/usr/share/kicad/footprints"
PROJECT_FP = os.path.join(ROOT, "hardware", "footprints")

# Fixed placement for connectors, ICs, power magnetics and switches.
# (x_mm, y_mm, rotation_deg, side)
FIXED = {
    "U1": (23.0, 38.0, 90, "top"),
    "U2": (8.5, 52.0, 0, "top"),
    "U3": (33.0, 33.0, 0, "top"),
    "U4": (6.0, 36.0, 0, "top"),
    "U5": (6.0, 29.0, 0, "top"),
    "U6": (10.0, 15.0, 0, "top"),
    "U7": (10.0, 10.0, 0, "top"),
    "U8": (12.0, 55.0, 0, "bottom"),
    "U9": (29.0, 57.5, 0, "top"),
    "T1": (29.0, 53.5, 0, "top"),
    "Q1": (24.0, 27.0, 0, "top"),
    "Q2": (31.0, 39.0, 0, "bottom"),
    "Q3": (31.0, 43.0, 0, "bottom"),
    "Q4": (16.0, 18.0, 0, "bottom"),
    "Q5": (21.0, 18.0, 0, "bottom"),
    "Q6": (16.0, 12.0, 0, "bottom"),
    "Q7": (21.0, 12.0, 0, "bottom"),
    "D1": (34.5, 27.0, 0, "top"),
    "D2": (11.0, 58.0, 0, "top"),
    "L1": (12.5, 35.0, 0, "top"),
    "L2": (12.5, 28.0, 0, "top"),
    "L3": (26.0, 15.5, 0, "top"),
    "L4": (7.0, 44.5, 0, "top"),
    "LED1": (17.0, 48.5, 0, "top"),
    "LED2": (20.5, 48.5, 0, "top"),
    "LED3": (24.0, 48.5, 0, "top"),
    "LED4": (27.5, 48.5, 0, "top"),
    "J1": (23.25, 4.0, 0, "top"),
    "J2": (12.0, 4.0, 0, "top"),
    "J3": (36.5, 43.0, 90, "top"),
    "J4": (20.0, 56.73, 180, "top"),
    "J5": (35.0, 48.8, 0, "top"),
    "J6": (2.5, 20.0, 0, "top"),
    "JP1": (26.0, 49.0, 0, "bottom"),
    "JP2": (29.0, 57.0, 0, "bottom"),
    "H1": (3.5, 3.5, 0, "top"),
    "H2": (36.5, 3.5, 0, "top"),
    "H3": (3.5, 58.5, 0, "top"),
    "H4": (36.5, 58.5, 0, "top"),
}

# Group anchors for bottom-side passives (mm).
ANCHORS = {
    "bq": (9.0, 49.0),
    "buck3": (9.0, 34.0),
    "buck5": (9.0, 27.0),
    "led": (29.0, 24.0),
    "laser": (32.0, 42.0),
    "protect": (13.0, 14.0),
    "sense": (18.0, 10.0),
    "mcu": (23.0, 40.0),
    "chassis": (8.0, 56.0),
    "tcpp": (29.0, 55.0),
}


def group_for(comp):
    note = comp.get("note", "").lower()
    nets = set(n for n in comp["pins"].values() if n)
    if any(k in note for k in ("vb", "pmid", "regn", "btst", "sdrv", "ts ", "prog", "batp", "i2c", "int pull", "stat pull", "ce pull")):
        return "bq"
    if any(k in note for k in ("3v3", "buck3")):
        return "buck3"
    if any(k in note for k in ("5v", "buck5")):
        return "buck5"
    if any(k in note for k in ("led driver", "uvlo", "iadj", "coff", "pgate", "current sense", "led output", "led en")):
        return "led"
    if "laser" in note:
        return "laser"
    if ("tcpp" in note or "connector-side" in note or "cc1 line" in note
            or "cc2 line" in note or "vbus ovp" in note):
        return "tcpp"
    if any(k in note for k in ("hy2120", "cell 1", "cell 2", "balance")):
        return "protect"
    if any(k in note for k in ("total pack", "ntc", "red led", "yellow led", "green led", "key", "adc")):
        return "sense"
    if "chassis" in note:
        return "chassis"
    return "mcu"


def mm(v):
    return pcbnew.FromMM(v)


def to_mm(v):
    return pcbnew.ToMM(v)


def bbox_mm(fp):
    bb = fp.GetBoundingBox(False, False)
    x1 = to_mm(bb.GetX())
    y1 = to_mm(bb.GetY())
    x2 = x1 + to_mm(bb.GetWidth())
    y2 = y1 + to_mm(bb.GetHeight())
    return (x1, y1, x2, y2)


def overlaps(a, b, margin=0.2):
    return not (a[2] + margin <= b[0] or b[2] + margin <= a[0] or
                a[3] + margin <= b[1] or b[3] + margin <= a[1])


def set_side(fp, side, x, y, rot):
    """Place fp at (x,y,rot) on the requested side, explicitly fixing layer."""
    pos = pcbnew.VECTOR2I(mm(x), mm(y))
    fp.SetPosition(pos)
    fp.SetOrientationDegrees(rot)
    want_top = (side == "top")
    is_top = (fp.GetLayer() == pcbnew.F_Cu)
    if is_top != want_top:
        fp.Flip(pos, False)
    fp.SetPosition(pos)
    fp.SetOrientationDegrees(rot)


def is_through_hole(fp):
    for pad in fp.Pads():
        if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            return True
    return False

def load_footprint(comp):
    fp_id = comp["footprint"]
    lib, name = fp_id.split(":", 1)
    if lib == "tactical":
        path = os.path.join(PROJECT_FP, "tactical.pretty")
    else:
        path = os.path.join(KICAD_FP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError(f"cannot load footprint {fp_id}")
    return fp


def configure_footprint(fp, comp):
    fp.SetReference(comp["ref"])
    fp.SetValue(comp["value"])
    # Hide reference/value text: keeps the silkscreen clean and avoids
    # silk-over-pad / silk-over-edge DRC noise.  Silkscreen outlines remain.
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    # Keep the footprint's own fields visible in the file, but not plotted.
    for field in fp.GetFields():
        field.SetVisible(False)
    # Move footprint silkscreen outlines to the fabrication layer.  This keeps
    # the board free of silk-to-pad / silk-to-edge DRC while preserving the
    # mechanical outline for assembly documentation.
    for item in fp.GraphicalItems():
        if item.GetLayer() == pcbnew.F_SilkS:
            item.SetLayer(pcbnew.F_Fab)
        elif item.GetLayer() == pcbnew.B_SilkS:
            item.SetLayer(pcbnew.B_Fab)


def make_board():
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(dd.BOARD_LAYERS)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_MinClearance = mm(0.15)
    ds.m_CopperEdgeClearance = mm(0.05)
    ds.m_HoleClearance = mm(0.15)
    ds.m_HoleToHoleMin = mm(0.2)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_ViasMinAnnularWidth = mm(0.10)
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_SilkClearance = mm(0.0)
    ds.m_MinSilkTextHeight = mm(0.8)
    ds.m_MinSilkTextThickness = mm(0.15)
    # One flexible default class for autorouting; power polygons are added
    # after routing to keep the high-current paths short and wide.
    ns = ds.m_NetSettings
    default = ns.GetDefaultNetclass()
    default.SetClearance(mm(0.15))
    default.SetTrackWidth(mm(0.25))
    default.SetViaDiameter(mm(0.45))
    default.SetViaDrill(mm(0.2))
    default.SetDiffPairWidth(mm(0.2))
    default.SetDiffPairGap(mm(0.2))

    # Outline: 40 x 62 mm rectangle.
    corners = [(0, 0), (dd.BOARD_W, 0), (dd.BOARD_W, dd.BOARD_H), (0, dd.BOARD_H)]
    for i in range(4):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % 4]
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.05))
        board.Add(seg)
    return board


def add_nets(board):
    nets = {}
    for name in dd.build_nets():
        net = pcbnew.NETINFO_ITEM(board, name)
        board.Add(net)
        nets[name] = net
    return nets


def place_fixed_and_collect(board, nets):
    placed = {}
    obstacles_top = []
    obstacles_bottom = []
    for comp in dd.COMPONENTS:
        ref = comp["ref"]
        if ref not in FIXED:
            continue
        x, y, rot, side = FIXED[ref]
        fp = load_footprint(comp)
        configure_footprint(fp, comp)
        board.Add(fp)
        set_side(fp, side, x, y, rot)
        # Assign nets
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in comp["pins"]:
                netname = comp["pins"][num]
                if netname:
                    pad.SetNet(nets[netname])
        placed[ref] = fp
        bb = bbox_mm(fp)
        if side == "top":
            obstacles_top.append((ref, bb))
        else:
            obstacles_bottom.append((ref, bb))
        # Through-hole parts occupy both sides.
        if is_through_hole(fp):
            if side == "top":
                obstacles_bottom.append((ref, bb))
            else:
                obstacles_top.append((ref, bb))
    return placed, obstacles_top, obstacles_bottom


def spiral_candidates(tx, ty, max_r=28.0, step=0.5):
    yield tx, ty
    n = int(max_r / step)
    for ring in range(1, n + 1):
        r = ring * step
        for i in range(-ring, ring + 1):
            yield tx + i * step, ty - ring * step
            yield tx + i * step, ty + ring * step
        for j in range(-ring + 1, ring):
            yield tx - ring * step, ty + j * step
            yield tx + ring * step, ty + j * step


def place_passives(board, nets, placed, obstacles_top, obstacles_bottom):
    # Track placed bbox lists; keep refs for debugging.
    top_list = list(obstacles_top)
    bottom_list = list(obstacles_bottom)
    unplaced = []
    for comp in dd.COMPONENTS:
        ref = comp["ref"]
        if ref in FIXED:
            continue
        grp = group_for(comp)
        tx, ty = ANCHORS.get(grp, (20.0, 31.0))
        fp = load_footprint(comp)
        configure_footprint(fp, comp)
        board.Add(fp)
        # Assign nets before placement
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in comp["pins"]:
                netname = comp["pins"][num]
                if netname:
                    pad.SetNet(nets[netname])
        chosen = None
        for side, obstacle_list in (("bottom", bottom_list), ("top", top_list)):
            for cand_x, cand_y in spiral_candidates(tx, ty):
                if not (0.5 <= cand_x <= dd.BOARD_W - 0.5 and 0.5 <= cand_y <= dd.BOARD_H - 0.5):
                    continue
                for rot in (0, 90):
                    set_side(fp, side, cand_x, cand_y, rot)
                    bb = bbox_mm(fp)
                    if bb[0] < 0.5 or bb[1] < 0.5 or bb[2] > dd.BOARD_W - 0.5 or bb[3] > dd.BOARD_H - 0.5:
                        continue
                    if any(overlaps(bb, ob[1], 0.2) for ob in obstacle_list):
                        continue
                    chosen = (side, cand_x, cand_y, rot, bb)
                    break
                if chosen:
                    break
            if chosen:
                break
        if not chosen:
            unplaced.append(ref)
            continue
        side, cx, cy, rot, bb = chosen
        set_side(fp, side, cx, cy, rot)
        if side == "bottom":
            bottom_list.append((ref, bb))
        else:
            top_list.append((ref, bb))
        placed[ref] = fp
        comp["_side"] = side
        comp["_pos"] = (cx, cy, rot)
    return placed, unplaced


def main():
    errs, _ = dd.validate()
    if errs:
        raise SystemExit("\n".join(errs))
    board = make_board()
    nets = add_nets(board)
    placed, obs_top, obs_bot = place_fixed_and_collect(board, nets)
    placed, unplaced = place_passives(board, nets, placed, obs_top, obs_bot)
    if unplaced:
        print("UNPLACED:", unplaced)
    # Board stats
    print(f"footprints: {len(board.GetFootprints())}")
    print(f"nets: {board.GetNetCount()}")
    print(f"tracks: {len(board.GetTracks())}")
    pcbnew.SaveBoard(PCB_PATH, board)
    print("saved", PCB_PATH)
    # Export DSN for FreeRouting
    os.makedirs(os.path.dirname(DSN_PATH), exist_ok=True)
    ok = pcbnew.ExportSpecctraDSN(board, DSN_PATH)
    print("DSN export:", ok, DSN_PATH)


if __name__ == "__main__":
    main()
