#!/bin/bash
# plot.sh out layers... : render selected layers to PNG
cd "$(dirname "$0")/.."; o=$1; shift
"/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" pcb export pdf --mode-single --page-size-mode 2 --include-border-title=false -l "$1" $2 -o build/$o.pdf smart_surgical_toolhead/smart_surgical_toolhead.kicad_pcb >/dev/null 2>&1 || "/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" pcb export pdf --mode-single -l "$1" $2 -o build/$o.pdf smart_surgical_toolhead/smart_surgical_toolhead.kicad_pcb
"$LOCALAPPDATA/Programs/Python/Python313/python.exe" -W ignore -c "
import pymupdf;p=pymupdf.open('build/$o.pdf')[0];k=72/25.4;r=pymupdf.Rect(99*k,59*k,146*k,96*k)
if p.rect.width<300: r=p.rect
p.get_pixmap(matrix=pymupdf.Matrix(9,9),clip=r).save('build/$o.png')"
