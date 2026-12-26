#!/usr/bin/python3
import os, sys, pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'hardware', 'tactical-light.kicad_pcb')
SES = os.path.join(ROOT, 'hardware', 'production', 'tactical-light.ses')
board = pcbnew.LoadBoard(PCB)
ok = pcbnew.ImportSpecctraSES(board, SES)
print('import SES:', ok)
print('tracks:', len(board.GetTracks()))
pcbnew.SaveBoard(PCB, board)
print('saved', PCB)
