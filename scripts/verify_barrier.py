"""Independent check on the saved board: smallest robot-to-patient copper distance, projected through all layers.
Projection makes this a worst case: two items on different layers count as if they shared one."""
import sys, os, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import *
b = pcbnew.LoadBoard(f"{NAME}/{NAME}.kicad_pcb"); mm = pcbnew.ToMM
rob = {n if n[:3] == "GND" else "/" + n for n in ROBOT_NETS}
side = {True: pcbnew.SHAPE_POLY_SET(), False: pcbnew.SHAPE_POLY_SET()}
LY = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]; err = pcbnew.FromMM(.002); n = {True: 0, False: 0}
unowned = []
def add(it, isrob):
    n[isrob] += 1
    for l in LY:
        if it.IsOnLayer(l):
            if isinstance(it, pcbnew.ZONE): side[isrob].Append(it.GetFilledPolysList(l))
            else: it.TransformShapeToPolygon(side[isrob], l, 0, err, pcbnew.ERROR_OUTSIDE)
for f in b.GetFootprints():
    for p in f.Pads():
        nn = p.GetNetname()
        if not p.GetNumber(): continue
        r = nn in rob or (nn.startswith("unconnected") and f.GetReference() in ROBOT_REFS + ["U2"])
        add(p, r)
for t in b.GetTracks(): add(t, t.GetNetname() in rob)
for z in b.Zones():
    if not z.GetIsRuleArea(): add(z, z.GetNetname() in rob)
bb = {k: v.BBox() for k, v in side.items()}
print("robot items", n[True], "rightmost copper x = %.3f" % (mm(bb[True].GetRight()) - 100))
print("patient items", n[False], "leftmost copper x = %.3f" % (mm(bb[False].GetLeft()) - 100))
gap = mm(bb[False].GetLeft() - bb[True].GetRight()); print("minimum barrier distance >= %.3f mm" % gap, "PASS" if gap >= 8 else "FAIL")
fp = {f.GetReference(): f for f in b.GetFootprints()}
print("\npolarity (pad 1 = cathode):")
for r in ("D1", "D2", "D3", "D5", "LED1", "LED2"): print(" ", r, {p.GetNumber(): p.GetNetname() for p in fp[r].Pads()})
