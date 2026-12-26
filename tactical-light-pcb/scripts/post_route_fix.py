#!/usr/bin/python3
"""Post-route fixes: BQ_BATP width and BQ25798 GND thermal relief."""
import os, pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'hardware', 'tactical-light.kicad_pcb')
b = pcbnew.LoadBoard(PCB)
n = 0
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    if t.GetNetname() == 'BQ_BATP' and pcbnew.ToMM(t.GetWidth()) < 0.25:
        t.SetWidth(pcbnew.FromMM(0.25))
        n += 1
print('widened BQ_BATP tracks:', n)
fp = b.FindFootprintByReference('U2')
if fp:
    for pad in fp.Pads():
        if pad.GetNumber() in ('10', '11', '27'):
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
fp = b.FindFootprintByReference('R52')
if fp:
    for pad in fp.Pads():
        if pad.GetNumber() == '2':
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pcbnew.SaveBoard(PCB, b)
print('saved')
