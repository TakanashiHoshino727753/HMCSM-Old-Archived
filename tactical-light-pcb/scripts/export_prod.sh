#!/bin/bash
set -e
cd "$(dirname "$0")/../hardware"
kicad-cli sch erc --severity-all -o production/erc.rpt --exit-code-violations tactical-light.kicad_sch
kicad-cli sch export pdf -o production/tactical-light-schematic.pdf tactical-light.kicad_sch
kicad-cli pcb drc --severity-all -o production/drc-final.rpt --exit-code-violations tactical-light.kicad_pcb
rm -rf production/gerbers && mkdir -p production/gerbers
kicad-cli pcb export gerbers -o production/gerbers \
  -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts,F.Fab,B.Fab \
  --subtract-soldermask tactical-light.kicad_pcb
kicad-cli pcb export drill -o production/gerbers --format excellon --excellon-units mm \
  --generate-report --report-path production/drill-report.txt tactical-light.kicad_pcb
kicad-cli pcb export pos -o production/tactical-light-pos.csv --format csv --units mm \
  --side both --smd-only tactical-light.kicad_pcb
kicad-cli pcb export pdf -o production/tactical-light-preview.pdf \
  --layers F.Cu,F.Fab,Edge.Cuts,F.Mask tactical-light.kicad_pcb
cp ../firmware/build/tactical-light.bin ../firmware/build/tactical-light.hex production/firmware/
echo "production export complete"
