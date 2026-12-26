#!/usr/bin/python3
"""Post-route manual fixes: complete the last open net and widen neck-downs."""
import os
import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'hardware', 'tactical-light.kicad_pcb')
board = pcbnew.LoadBoard(PCB)


def mm(v):
    return pcbnew.FromMM(v)


def add_track(netname, layer, x1, y1, x2, y2, width=0.25):
    net = board.FindNet(netname)
    if net is None:
        raise RuntimeError(f'net {netname} not found')
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    tr.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    tr.SetWidth(mm(width))
    tr.SetLayer(layer)
    tr.SetNet(net)
    board.Add(tr)
    return tr


def add_via(netname, x, y, diameter=0.45, drill=0.2):
    net = board.FindNet(netname)
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    via.SetWidth(mm(diameter))
    via.SetDrill(mm(drill))
    via.SetViaType(pcbnew.VIATYPE_THROUGH)
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    board.Add(via)
    return via


# 1. Complete CHG_SDA: BQ25798 pin 15 -> via under the QFN body -> existing In1 track.
if not any(isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == 'CHG_SDA'
           and abs(pcbnew.ToMM(t.GetPosition().x) - 9.5) < 0.01
           and abs(pcbnew.ToMM(t.GetPosition().y) - 52.5) < 0.01
           for t in board.GetTracks()):
    add_track('CHG_SDA', pcbnew.F_Cu, 9.5, 53.9, 9.5, 52.5, 0.25)
    add_via('CHG_SDA', 9.5, 52.5)
    add_track('CHG_SDA', pcbnew.In1_Cu, 9.5, 52.5, 9.3126, 51.2085, 0.25)

# 2. FreeRouting necked two USB_DP_CONN segments down to 0.125 mm.  Bring them
#    back to the 0.15 mm board minimum.
for t in board.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    if t.GetNetname() == 'USB_DP_CONN' and pcbnew.ToMM(t.GetWidth()) < 0.15:
        t.SetWidth(mm(0.15))

pcbnew.SaveBoard(PCB, board)
print('manual fixes applied')
