"""Build the board from the exported netlist + design.py placement. usage: board.py [place|route]
place: footprints, outline, zones, keepout -> build/grid.json for the router
route: same board plus the tracks in build/routes.json, zones filled, saved to the project"""
import sys, os, json, math, xml.etree.ElementTree as ET
import pcbnew
from pcbnew import FromMM as MM, VECTOR2I
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = f"{ROOT}/{NAME}"
KI = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
OX, OY = 100.0, 60.0
M3 = "${KICAD10_3DMODEL_DIR}/"
MODELS = {"F1": M3 + "Resistor_SMD.3dshapes/R_1812_4532Metric.step", "U7": M3 + "Sensor_Distance.3dshapes/ST_VL53L1x.step",
          "U5": M3 + "Package_DFN_QFN.3dshapes/QFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm.step", "J1": "${KIPRJMOD}/SST.pretty/J1_visual.wrl"}
def wrl():
    """simple visual stand-in for the vertical 2x4 Micro-Fit header (not a dimensional model)"""
    I = 2.54; o = "#VRML V2.0 utf8\n"
    def b(x1, y1, x2, y2, z1, z2, c): 
        return (f"Transform {{ translation {(x1+x2)/2/I:.4f} {(y1+y2)/2/I:.4f} {(z1+z2)/2/I:.4f} children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {c} }} }} "
                f"geometry Box {{ size {abs(x2-x1)/I:.4f} {abs(y2-y1)/I:.4f} {(z2-z1)/I:.4f} }} }} ] }}\n")
    K, A = "0.08 0.08 0.08", "0.85 0.7 0.3"; x1, x2, y1, y2 = -3.55, 12.55, -4.8, 2.5
    o += b(x1, y1, x2, y2, .1, 2, K) + b(x1, y1, x2, y1 + 1, 2, 9.9, K) + b(x1, y2 - 1, x2, y2, 2, 9.9, K) + b(x1, y1, x1 + 1, y2, 2, 9.9, K) + b(x2 - 1, y1, x2, y2, 2, 9.9, K)
    for i in range(4):
        for r in (0, -3): o += b(3 * i - .32, r - .32, 3 * i + .32, r + .32, -3, 7, A)
    open(f"{OUT}/SST.pretty/J1_visual.wrl", "w").write(o)
wrl()
V = lambda x, y: VECTOR2I(MM(OX + x), MM(OY + y))
F, B_, I1, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
mode = sys.argv[1]
path = f"{OUT}/{NAME}.kicad_pcb"
if os.path.exists(path): os.remove(path)     # generated file, rebuilt each run
bd = pcbnew.NewBoard(path); bd.SetCopperLayerCount(4)
net = ET.parse(f"{ROOT}/build/net.xml").getroot()
nets, padnet = {}, {}
for n in net.find("nets"):
    ni = pcbnew.NETINFO_ITEM(bd, n.get("name")); bd.Add(ni); nets[n.get("name")] = ni
    for k in n: padnet[(k.get("ref"), k.get("pin"))] = n.get("name")
comp = {c.get("ref"): c for c in net.find("components")}
fps = {}
for p in parts:
    lib, name = p["fp"].split(":")
    f = pcbnew.FootprintLoad(f"{OUT}/SST.pretty" if lib == "SST" else f"{KI}/{lib}.pretty", name)
    f.SetFPIDAsString(p["fp"]); f.SetReference(p["ref"]); f.SetValue(p["val"])
    c = comp[p["ref"]]
    f.SetPath(pcbnew.KIID_PATH(c.find("sheetpath").get("tstamps") + c.find("tstamps").text.split()[0]))
    f.SetSheetname("/"); f.SetSheetfile(f"{NAME}.kicad_sch")
    f.SetField("MPN", p["mpn"]); [g.SetVisible(False) for g in f.GetFields() if g.GetName() == "MPN"]
    x, y, r, side = p["pcb"]; bd.Add(f); f.SetPosition(V(x, y))
    if side == "B": f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(r + 180 if side == "B" else r)   # so pad 1 mirrors left-right, y unchanged
    for pad in f.Pads():
        nn = padnet.get((p["ref"], pad.GetNumber()))
        if nn: pad.SetNet(nets[nn])
    f.Value().SetVisible(False)
    if p["ref"][0] == "H": f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
    if p["ref"][:2] in ("TP", "JP"): f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
    fps[p["ref"]] = f
    if p["ref"] in MODELS:                 # KiCad ships no 3D model for these four footprints
        f.Models().clear(); m = pcbnew.FP_3DMODEL(); m.m_Filename = MODELS[p["ref"]]; m.m_Show = True
        f.Add3DModel(m)

# outline, 3 mm corner radius
def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(bd, pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetLayer(layer); s.SetWidth(MM(w)); bd.Add(s)
def arc(c, s0, ang):
    s = pcbnew.PCB_SHAPE(bd, pcbnew.SHAPE_T_ARC); s.SetCenter(V(*c)); s.SetStart(V(*s0)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); bd.Add(s)
r = 3.0
seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
arc((r, r), (0, r), 90); arc((W - r, r), (W - r, 0), 90); arc((W - r, H - r), (W, H - r), 90); arc((r, H - r), (r, H), 90)

def zone(name, layer, pts, prio=0, clr=0.2, solid=False):
    z = pcbnew.ZONE(bd); z.SetLayer(layer); z.SetNet(nets[name]); z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(clr)); z.SetMinThickness(MM(0.25)); z.SetThermalReliefGap(MM(0.2)); z.SetThermalReliefSpokeWidth(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for a in pts: o.Append(V(*a))
    bd.Add(z)
box = lambda x1, y1, x2, y2: [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
E = 0.4
rob, pat = box(E, E, BAR_L, H - E), box(BAR_R, E, W - E, H - E)
for l in (F, I1, B_): zone("GNDP", l, rob); zone("GNDS", l, pat)
[zone("/" + n, B_, pts, 5, .2, True) for n, pts in POURS]; zone("/+5V", I2, rob); zone("/+3V3", I2, pat)
# barrier: no tracks, vias, pads or pours on any layer
k = pcbnew.ZONE(bd); k.SetIsRuleArea(True); k.SetLayerSet(pcbnew.LSET.AllCuMask(4)); k.SetZoneName("ISOLATION_BARRIER")
k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowPads(True); k.SetDoNotAllowZoneFills(True); k.SetDoNotAllowFootprints(False)
o = k.Outline(); o.NewOutline()
for a in box(BAR_L + .03, 0, BAR_R - .03, H): o.Append(V(*a))
bd.Add(k)
# screw heads: keep copper 3.3 mm from every hole centre
holes = [(h, fps[h].GetPosition(), 3.3) for h in ("H1", "H2", "H3", "H4")] + [("J1_PEG", p.GetPosition(), .82) for p in fps["J1"].Pads() if not p.GetNumber()]
for h, c, rad in holes:
    z = pcbnew.ZONE(bd); z.SetIsRuleArea(True); z.SetLayerSet(pcbnew.LSET.AllCuMask(4)); z.SetZoneName(h + "_SCREW")
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for i in range(36): o.Append(VECTOR2I(int(c.x + MM(rad) * math.cos(i * math.pi / 18)), int(c.y + MM(rad) * math.sin(i * math.pi / 18))))
    bd.Add(z)
# silkscreen
def text(t, x, y, sz, layer=pcbnew.F_SilkS, ang=0, th=None):
    s = pcbnew.PCB_TEXT(bd); s.SetText(t); s.SetPosition(V(x, y)); s.SetLayer(layer); s.SetTextSize(VECTOR2I(MM(sz), MM(sz)))
    s.SetTextThickness(MM(th or max(.1, sz * .15))); s.SetTextAngleDegrees(ang); s.SetMirrored(layer == pcbnew.B_SilkS); bd.Add(s)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "silk.py"), encoding="utf8").read())

if mode == "place":
    # courtyard overlap report
    import itertools
    bb = {}
    for ref, f in fps.items():
        L = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
        bb[ref] = (f.IsFlipped(), f.GetCourtyard(L))
    for a, b in itertools.combinations(bb, 2):
        if bb[a][0] == bb[b][0]:
            s = pcbnew.SHAPE_POLY_SET(bb[a][1]); s.BooleanIntersection(bb[b][1])
            if s.Area() / 1e12 > .001: print("OVERLAP", a, b, round(s.Area() / 1e12, 2))
    pads = []
    for ref, f in fps.items():
        for p in f.Pads():
            poly = {}
            for nm, l in (("F", F), ("B", B_)):
                if p.IsOnLayer(l):
                    s = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, l, 0, MM(.005), pcbnew.ERROR_OUTSIDE)
                    if s.OutlineCount(): poly[nm] = [[pcbnew.ToMM(s.Outline(0).CPoint(i).x) - OX, pcbnew.ToMM(s.Outline(0).CPoint(i).y) - OY] for i in range(s.Outline(0).PointCount())]
            c = p.GetPosition()
            pads.append(dict(ref=ref, num=p.GetNumber(), net=p.GetNetname(), x=pcbnew.ToMM(c.x) - OX, y=pcbnew.ToMM(c.y) - OY, poly=poly,
                             hole=pcbnew.ToMM(p.GetDrillSize().x), nc=ref not in ROBOT_REFS and "P" or "R"))
    for n, pts in POURS:
        pads.append(dict(ref="POUR", num="1", net="/" + n, x=pts[0][0], y=pts[0][1], poly={"B": pts}, hole=0, nc="R"))
    json.dump(dict(W=W, H=H, bar=[BAR_L, BAR_R], pads=pads, screws=[[3.5, 3.5], [3.5, 31.5], [41.5, 3.5], [41.5, 31.5]],
                   power=[("" if n[:3] == "GND" else "/") + n for n in POWER_NETS]), open(f"{ROOT}/build/grid.json", "w"))
    print("pads", len(pads))
else:
    rt = json.load(open(f"{ROOT}/build/routes.json")); L = {0: F, 1: B_}
    for t in rt["tracks"]:
        s = pcbnew.PCB_TRACK(bd); s.SetStart(V(t[1], t[2])); s.SetEnd(V(t[3], t[4])); s.SetWidth(MM(t[5])); s.SetLayer(L[t[0]]); s.SetNet(nets[t[6]]); bd.Add(s)
    for v in rt["vias"]:
        s = pcbnew.PCB_VIA(bd); s.SetPosition(V(v[0], v[1])); s.SetDrill(MM(v[2])); s.SetWidth(MM(v[3])); s.SetNet(nets[v[4]]); bd.Add(s)
bd.BuildConnectivity(); pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
bd.GetTitleBlock().SetTitle("Smart Surgical Toolhead"); bd.GetTitleBlock().SetRevision("B"); bd.GetTitleBlock().SetDate("2026-12-23"); bd.GetTitleBlock().SetCompany("DRAFT - not verified for patient use")
pro = open(f"{OUT}/{NAME}.kicad_pro").read()          # SaveBoard rewrites project settings; keep ours
pcbnew.SaveBoard(path, bd); open(f"{OUT}/{NAME}.kicad_pro", "w").write(pro)
print("saved", mode)
