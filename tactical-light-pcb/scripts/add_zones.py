#!/usr/bin/python3
"""Add power/ground copper pours and fill them one at a time."""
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

def add_zone(board, layer, netname, priority):
    net = board.FindNet(netname)
    if net is None:
        raise RuntimeError(f'net {netname} not found')
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(priority)
    o = z.Outline()
    o.NewOutline()
    for x, y in [(0.2, 0.2), (39.8, 0.2), (39.8, 61.8), (0.2, 61.8)]:
        o.Append(mm(x), mm(y))
    board.Add(z)
    return z

board = pcbnew.LoadBoard(PCB)
for z in list(board.Zones()):
    board.Remove(z)
pcbnew.SaveBoard(PCB, board)
board = pcbnew.LoadBoard(PCB)
for layer, net, prio in ZONES:
    add_zone(board, layer, net, prio)
pcbnew.SaveBoard(PCB, board)
print('zones added:', len(board.Zones()))

for layer, net, prio in ZONES:
    b = pcbnew.LoadBoard(PCB)
    targets = [z for z in b.Zones() if z.GetLayer() == layer and z.GetNetname() == net]
    if not targets:
        continue
    pcbnew.ZONE_FILLER(b).Fill(targets)
    pcbnew.SaveBoard(PCB, b)
    print('filled', b.GetLayerName(layer), net)
