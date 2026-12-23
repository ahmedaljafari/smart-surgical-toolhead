#!/bin/bash
# place -> route -> build -> DRC with schematic parity. arg: router seconds
cd "$(dirname "$0")/.."; K="/c/Program Files/KiCad/10.0/bin"; N=smart_surgical_toolhead
"$K/python.exe" scripts/board.py place || exit 1
node scripts/route.js ${1:-55} || exit 1
"$K/python.exe" scripts/board.py route || exit 1
"$K/kicad-cli.exe" pcb drc --refill-zones --save-board --schematic-parity --severity-all --format json -o build/drc.json $N/$N.kicad_pcb | tail -4
"$K/python.exe" - <<'P'
import json,collections
d=json.load(open("build/drc.json"))
for k in ("violations","unconnected_items","schematic_parity"):
    v=d[k]; print(k,len(v),dict(collections.Counter((x["severity"][0]+":"+x["type"]) for x in v)))
    for x in v[:16]: print("  ",x["type"],x["description"][:110],[(i["description"][:60],round(i["pos"]["x"]-100,2),round(i["pos"]["y"]-60,2)) for i in x["items"]])
P
