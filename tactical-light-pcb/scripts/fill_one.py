#!/usr/bin/python3
import os, sys, pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'hardware', 'tactical-light.kicad_pcb')
idx = int(sys.argv[1])
b = pcbnew.LoadBoard(PCB)
zones = list(b.Zones())
if idx >= len(zones):
    print('no zone', idx); sys.exit(1)
z = zones[idx]
print('filling', idx, b.GetLayerName(z.GetLayer()), z.GetNetname())
pcbnew.ZONE_FILLER(b).Fill([z])
pcbnew.SaveBoard(PCB, b)
print('saved')
