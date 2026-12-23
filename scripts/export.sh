#!/bin/bash
# export everything from the saved board and schematic
cd "$(dirname "$0")/.."; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"; N=smart_surgical_toolhead; B=$N/$N.kicad_pcb; S=$N/$N.kicad_sch
rm -rf fabrication images; mkdir -p fabrication/gerbers images      # generated output only
( "$K" pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o fabrication/gerbers/ $B
  "$K" pcb export drill --format excellon --excellon-separate-th -o fabrication/gerbers/ $B ) >/dev/null &
"$K" pcb export pos --format csv --units mm --side both --exclude-dnp -o fabrication/positions.csv $B >/dev/null &
"$K" sch export bom --fields "Reference,Value,Footprint,MPN,\${QUANTITY}" --labels "Ref,Value,Footprint,Part,Qty" --group-by "Value,Footprint,MPN" --exclude-dnp -o fabrication/bom.csv $S >/dev/null &
"$K" sch export pdf -o schematic.pdf $S >/dev/null &
wait
"$K" pcb render --side top --quality basic -w 1200 --height 960 --zoom 1.0 -o images/top.png $B >/dev/null 2>&1 &
"$K" pcb render --side bottom --quality basic -w 1200 --height 960 --zoom 1.0 -o images/bottom.png $B >/dev/null 2>&1 &
"$K" pcb render --side top --rotate "-40,0,25" --perspective --quality basic -w 1200 --height 900 -o images/3d.png $B >/dev/null 2>&1 &
wait
"/c/Program Files/KiCad/10.0/bin/python.exe" -c "import shutil;shutil.make_archive('fabrication/gerbers','zip','fabrication/gerbers')"
find fabrication images schematic.pdf -type f | xargs ls -la | awk '{print $5,$9}'
