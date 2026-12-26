#!/usr/bin/python3
import os, pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'hardware', 'tactical-light.kicad_pcb')
def mm(v): return pcbnew.FromMM(v)
ZONES = [
    (pcbnew.F_Cu,   'GND',   0),
    (pcbnew.In1_Cu, 'GND',   0),
    (pcbnew.In2_Cu, 'SYS',   1),
    (pcbnew.In3_Cu, 'BAT_P', 1),
    (pcbnew.In4_Cu, 'GND',   0),
    (pcbnew.B_Cu,   'GND',   0),
]
board = pcbnew.LoadBoard(PCB)
for layer, netname, prio in ZONES:
    net = board.FindNet(netname)
    if net is None:
        raise RuntimeError(netname)
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(prio)
    o = z.Outline()
    o.NewOutline()
    for x, y in [(0.2, 0.2), (39.8, 0.2), (39.8, 61.8), (0.2, 61.8)]:
        o.Append(mm(x), mm(y))
    board.Add(z)
pcbnew.SaveBoard(PCB, board)
print('added', len(board.Zones()))
