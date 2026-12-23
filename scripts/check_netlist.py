"""Compare the netlist KiCad extracts from the drawn wires with design.py, pin by pin."""
import sys, os, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import parts
got = {(n.get("ref"), n.get("pin")): x.get("name").lstrip("/") for x in ET.parse("build/net.xml").getroot().find("nets") for n in x}
bad = [(p["ref"], k, v, got.get((p["ref"], k))) for p in parts for k, v in p["nets"].items() if v and got.get((p["ref"], k)) != v]
nc = [(p["ref"], k, got[(p["ref"], k)]) for p in parts for k, v in p["nets"].items() if v is None and not got.get((p["ref"], k), "unconnected").startswith("unconnected")]
print("pins checked", sum(1 for p in parts for v in p["nets"].values() if v), "wrong", bad[:15], "NC wrong", nc)
