#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PCB="$ROOT/hardware/kicad/tactical-light.kicad_pcb"
OUT="$ROOT/hardware/production"
mkdir -p "$OUT/gerber"

kicad-cli pcb export gerbers \
  --output "$OUT/gerber" \
  --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
  "$PCB"

kicad-cli pcb export drill \
  --output "$OUT/gerber/" \
  --format excellon \
  --drill-origin absolute \
  --excellon-units mm \
  --excellon-separate-th \
  --generate-report \
  --report-path "$OUT/drill-report.txt" \
  "$PCB"

kicad-cli pcb export pos \
  --format csv --units mm --side both \
  --output "$OUT/positions.csv" "$PCB"

kicad-cli pcb drc --format json -o "$OUT/drc.json" "$PCB" || true
echo "Exported to $OUT"
