#!/bin/bash
# generate schematic, then ERC, netlist and PDF in parallel
cd "$(dirname "$0")/.."; K="/c/Program Files/KiCad/10.0/bin"; N=smart_surgical_toolhead
"$K/python.exe" scripts/gen_sch.py || exit 1
mkdir -p build
"$K/kicad-cli.exe" sch erc --severity-all --format json -o build/erc.json $N/$N.kicad_sch > build/erc.log 2>&1 &
"$K/kicad-cli.exe" sch export netlist --format kicadxml -o build/net.xml $N/$N.kicad_sch > build/net.log 2>&1 &
"$K/kicad-cli.exe" sch export pdf -o build/sch.pdf $N/$N.kicad_sch > build/pdf.log 2>&1 &
wait; python scripts/check_netlist.py; cat build/*.log
"$K/python.exe" - <<'P'
import json,collections
d=json.load(open("build/erc.json"));v=[x for s in d["sheets"] for x in s["violations"]]
print("ERC",collections.Counter((x["severity"],x["type"]) for x in v))
for x in v[:40]: print(x["severity"],x["type"],x["description"][:90],[i["description"][:70] for i in x["items"]])
P
