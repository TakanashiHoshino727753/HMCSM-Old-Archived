#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Import FreeRouting SES, add GND planes (filled one layer at a time), save."""
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parent.parent
PCB = ROOT / "hardware" / "kicad" / "tactical-light.kicad_pcb"
SES = ROOT / "hardware" / "kicad" / "tactical-light.ses"


def add_gnd_zone(board, layer, inset=0.4):
    z = pcbnew.ZONE(board)
    poly = pcbnew.SHAPE_POLY_SET()
    poly.NewOutline()
    for x, y in [(inset, inset), (40.0 - inset, inset),
                 (40.0 - inset, 62.0 - inset), (inset, 62.0 - inset)]:
        poly.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    z.SetOutline(poly)
    z.SetLayer(layer)
    z.SetNet(board.FindNet("GND"))
    z.SetLocalClearance(pcbnew.FromMM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    board.Add(z)
    return z


def main():
    board = pcbnew.LoadBoard(str(PCB))
    if SES.exists():
        print("ImportSpecctraSES:", pcbnew.ImportSpecctraSES(board, str(SES)))
        pcbnew.SaveBoard(str(PCB), board)
    else:
        print("SES not found:", SES)

    # FreeRouting can leave 0.45/0.35 vias with 0.05 mm annular; reduce drill to 0.20.
    board = pcbnew.LoadBoard(str(PCB))
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            w = round(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)), 3)
            d = round(pcbnew.ToMM(t.GetDrillValue()), 3)
            if w - d < 0.2:
                t.SetDrill(pcbnew.FromMM(max(0.2, w - 0.2)))
    pcbnew.SaveBoard(str(PCB), board)

    # Fill GND zones one layer at a time (KiCad 9 headless crashes on multi-zone fill).
    for layer in (pcbnew.In1_Cu, pcbnew.B_Cu):
        board = pcbnew.LoadBoard(str(PCB))
        if not any(z.GetLayer() == layer and z.GetNetname() == "GND" for z in board.Zones()):
            add_gnd_zone(board, layer)
        board.BuildConnectivity()
        print("fill layer", layer, pcbnew.ZONE_FILLER(board).Fill(board.Zones()))
        pcbnew.SaveBoard(str(PCB), board)

    board = pcbnew.LoadBoard(str(PCB))
    print("tracks:", len(board.GetTracks()), "zones:", len(board.Zones()))


if __name__ == "__main__":
    main()
