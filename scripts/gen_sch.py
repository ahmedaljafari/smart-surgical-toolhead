"""Generate project library, .kicad_sch, .kicad_pro and .kicad_dru from design.py."""
import json, math, os, re, uuid
from design import *

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), NAME)
KI = "C:/Program Files/KiCad/10.0/share/kicad"
os.makedirs(OUT + "/SST.pretty", exist_ok=True)
G = 2.54
NS = uuid.UUID("6d9d8fc0-ba4e-42a9-a4fd-14eb8992ca64")
uid = lambda s: str(uuid.uuid5(NS, s))
ROOT = uid("root")
q = lambda s: '"' + s.replace('"', '\\"') + '"'


# ---- minimal s-expression reader/writer
def parse(t):
    st = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', t):
        if m[2] == "(": st.append([])
        elif m[2] == ")": x = st.pop(); st[-1].append(x)
        elif m[3] is not None: st[-1].append(m[3])
        else: st[-1].append('"' + m[1] + '"')
    return st[0][0]


def dump(x):
    return x if isinstance(x, str) else "(" + " ".join(dump(i) for i in x) + ")"


kids = lambda s, k: [i for i in s if isinstance(i, list) and i and i[0] == k]


# ---- project symbols (pin numbers taken from the manufacturers' datasheets)
def box(name, desc, left, right, w=17.78):
    """left/right: (number, name, type) or None for a gap"""
    n = max(len(left), len(right)); h = (n + 1) * G / 2; h = math.ceil(h / G) * G
    s = f'(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
    s += f'(property "Reference" "U" (at 0 {h+1.27:.2f} 0) (effects (font (size 1.27 1.27))))'
    s += f'(property "Value" "{name}" (at 0 {-h-1.27:.2f} 0) (effects (font (size 1.27 1.27))))'
    s += '(property "Footprint" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))'
    s += '(property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))'
    s += f'(property "Description" "{desc}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))'
    s += f'(symbol "{name}_0_1" (rectangle (start {-w/2} {h}) (end {w/2} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))'
    s += f'(symbol "{name}_1_1"'
    for side, col, a in ((-1, left, 0), (1, right, 180)):
        for i, p in enumerate(col):
            if p:
                y = h - G * (i + 1)
                s += f'(pin {p[2]} line (at {side*(w/2+G):.2f} {y:.2f} {a}) (length 2.54) (name {q(p[1])} (effects (font (size 1.27 1.27)))) (number "{p[0]}" (effects (font (size 1.27 1.27)))))'
    return s + "))"


I, O, OD, PI, PO, PA, B, N = "input", "output", "open_collector", "power_in", "power_out", "passive", "bidirectional", "no_connect"
CUSTOM = {
 "LMR16006X": box("LMR16006X", "60V 600mA 700kHz buck, 65V abs max", [(5, "VIN", PI), (4, "~{SHDN}", I), None, (2, "GND", PI)],
                  [(1, "CB", PA), (6, "SW", O), None, (3, "FB", I)]),
 "UCC12050": box("UCC12050", "Isolated 500mW DC/DC, reinforced, 2 MOPP at 250VRMS",
     [(3, "VINP", PI), (1, "EN", I), (4, "SYNC", I), (5, "SYNC_OK", OD), (2, "GNDP", PI), (6, "NC", PA), (7, "NC", PA), (8, "NC", PA)],
     [(14, "VISO", PA), (13, "SEL", I), (15, "GNDS", PI), (16, "GNDS", PA), (9, "GNDS", PA), (10, "NC", PA), (11, "NC", PA), (12, "NC", PA)], 22.86),
 "ISO1042DW": box("ISO1042DW", "Reinforced isolated CAN FD transceiver, SOIC-16W",
     [(16, "VCC2", PI), (11, "VCC2", PI), (13, "CANH", B), (12, "CANL", B), (14, "NC", PA), (15, "GND2", PI), (9, "GND2", PI), (10, "GND2", PI)],
     [(1, "VCC1", PI), (3, "TXD", I), (5, "RXD", O), (4, "NC", PA), (6, "NC", PA), (7, "NC", PA), (2, "GND1", PI), (8, "GND1", PI)], 22.86),
 "ISO7720FDWV": box("ISO7720FDWV", "Dual reinforced digital isolator, default low, 2 MOPP at 250VRMS",
     [(8, "VCC2", PI), (7, "OUTA", O), (6, "OUTB", O), (5, "GND2", PI)], [(1, "VCC1", PI), (2, "INA", I), (3, "INB", I), (4, "GND1", PI)], 22.86),
 "TMP117DRV": box("TMP117DRV", "0.1C temperature sensor, I2C 0x48 with ADD0 low",
     [(5, "V+", PI), (1, "SCL", I), (6, "SDA", B), (4, "ADD0", I)], [(3, "ALERT", OD), None, (7, "EP", PA), (2, "GND", PI)]),
 "NAU7802": box("NAU7802", "24-bit bridge ADC, I2C 0x2A",
     [(1, "REFP", PA), (3, "VIN1P", PA), (2, "VIN1N", PA), (5, "VIN2P", PA), (4, "VIN2N", PA), (6, "VBG", PA), (7, "REFN", PA), (8, "AVSS", PI)],
     [(16, "AVDD/LDO", PA), (15, "DVDD", PI), (13, "SCLK", I), (14, "SDIO", B), (12, "DRDY", O), (10, "XIN", I), (11, "XOUT", O), (9, "DVSS", PI)]),
 "BMI270": box("BMI270", "6-axis IMU, I2C 0x68 with SDO low",
     [(8, "VDD", PI), (5, "VDDIO", PI), (12, "CSB", I), (13, "SCx", I), (14, "SDx", B), (1, "SDO", PA), (7, "GND", PI), (6, "GNDIO", PI)],
     [(4, "INT1", B), (9, "INT2", B), (2, "ASDx", B), (3, "ASCx", B), (10, "OCSB", I), (11, "OSDO", O)]),
}
_g = next(x for x in kids(parse(open(f"{KI}/symbols/power.kicad_sym", encoding="utf8").read()), "symbol") if x[1] == '"GND"')
CUSTOM["GNDP"] = dump(json.loads(json.dumps(_g).replace('\\"GND\\"', '\\"GNDP\\"').replace("GND_", "GNDP_")))
open(f"{OUT}/SST.kicad_sym", "w", encoding="utf8", newline="\n").write(
    '(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n' + "\n".join(CUSTOM.values()) + "\n)\n")

# wide-body land pattern that keeps > 8 mm between the pad rows (gap 8.15 mm)
src = open(f"{KI}/footprints/Package_SO.pretty/SOIC-16W_7.5x10.3mm_P1.27mm.kicad_mod", encoding="utf8").read()
src = src.replace("SOIC-16W_7.5x10.3mm_P1.27mm", "SOIC-16W_HV_8.1mm", 1)
src = re.sub(r"\(at (-?)4\.65 ", r"(at \g<1>4.9 ", src).replace("(size 2.05 0.6)", "(size 1.65 0.6)")
open(f"{OUT}/SST.pretty/SOIC-16W_HV_8.1mm.kicad_mod", "w", encoding="utf8", newline="\n").write(src)
# DRV8871 pad with its thermal vias in one row: the stock six-via version lands on the CAN parts fitted on the other face
import re as _re
hn = "Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias"
h = open(f"{KI}/footprints/Package_SO.pretty/{hn}.kicad_mod", encoding="utf8").read().replace(hn, "HTSOP-8_DRV8871_3via", 1)
h = _re.sub(r'\t\(pad "9" thru_hole.*?\n\t\)\n', "", h, flags=_re.S)
h, k = _re.subn(r'\t\(pad "9" smd rect\s+\(at 0 0\)\s+\(size 2\.6 3\.3\).*?\n\t\)\n', "".join(
    f'\t(pad "9" thru_hole circle (at {x} 0.1) (size 0.6 0.6) (drill 0.3) (layers "*.Cu") (remove_unused_layers no) (zone_connect 2))\n' for x in (-0.9, 0, 0.9)), h, flags=_re.S)
assert k == 1 and h.count("thru_hole") == 3
open(f"{OUT}/SST.pretty/HTSOP-8_DRV8871_3via.kicad_mod", "w", encoding="utf8", newline="\n").write(h)
for f, typ, uri in (("sym-lib-table", "sym_lib_table", "SST.kicad_sym"), ("fp-lib-table", "fp_lib_table", "SST.pretty")):
    open(f"{OUT}/{f}", "w", newline="\n").write(f'({typ}\n  (version 7)\n  (lib (name "SST")(type "KiCad")(uri "${{KIPRJMOD}}/{uri}")(options "")(descr "Smart Surgical Toolhead"))\n)\n')

# ---- library symbols, flattened
cache, libs = {}, {}


def lib(libid):
    if libid in cache: return cache[libid]
    l, n = libid.split(":")
    if l == "SST": s = parse(CUSTOM[n])
    else:
        if l not in libs: libs[l] = parse(open(f"{KI}/symbols/{l}.kicad_sym", encoding="utf8").read())
        find = lambda nm: next(x for x in kids(libs[l], "symbol") if x[1] == q(nm))
        s = json.loads(json.dumps(find(n))); e = kids(s, "extends")
        if e:
            b = json.loads(json.dumps(find(e[0][1].strip('"')))); bn = b[1].strip('"')
            over = {p[1]: p for p in kids(s, "property")}
            b = [over.pop(x[1], x) if isinstance(x, list) and x[0] == "property" else x for x in b]
            for x in kids(b, "symbol"): x[1] = x[1].replace(bn, n, 1)
            s = b
    s[1] = q(libid)
    pins = {}
    for u in kids(s, "symbol"):
        for p in kids(u, "pin"):
            a = kids(p, "at")[0]; pins[kids(p, "number")[0][1].strip('"')] = (float(a[1]), float(a[2]), int(float(a[3])) if len(a) > 3 else 0)
    cache[libid] = (s, pins)
    return cache[libid]


soft = []
body, f2 = [], lambda v: f"{round(v, 4):g}"
fx = lambda j="", sz=1.27: f"(effects (font (size {sz} {sz})){' (justify ' + j + ')' if j else ''})"


def wire(x1, y1, x2, y2):
    body.append(f'(wire (pts (xy {f2(x1)} {f2(y1)}) (xy {f2(x2)} {f2(y2)})) (stroke (width 0) (type default)) (uuid "{uid(f"w{x1},{y1},{x2},{y2}")}"))')


def inst(ref, libid, val, x, y, rot, props, pins, power=False):
    s, lp = lib(libid)
    ys = [p[1] for p in lp.values()] or [0]; xs = [p[0] for p in lp.values()] or [0]
    small = libid.split(":")[0] in ("Device", "Jumper") and not libid.endswith("GND24")
    fa = rot % 180
    if power:
        rp = (x, y, ""); vp = (x, y + (3.8 if val.startswith("GND") else -3.8), "")
        if rot == 90: vp = (x + 3, y, "left")
        if rot == 270: vp = (x - 3, y, "right")
    elif small and fa == 0: rp, vp = (x + 2.2, y - 1.1, "left"), (x + 2.2, y + 1.4, "left")
    elif small: rp, vp = (x, y - 2.3, ""), (x, y + 2.5, "")
    else:
        # fields go just outside the symbol outline
        r = [abs(float(v)) for u in kids(s, "symbol") for g in kids(u, "rectangle") for k in ("start", "end") for v in kids(g, k)[0][2:3]]
        t = max(r or [max(abs(v) for v in ys)]) + 1.6
        rp, vp = (x, y - t, ""), (x, y + t, "")
        if libid.startswith("MCU"): rp, vp = (x + 12, y - t, "left"), (x + 12, y + t, "left")
        if libid.startswith("Connector_Generic_M"): rp, vp = (x - 3, y - 1.3, "right"), (x - 3, y + 1.3, "right")
        if libid.startswith(("Sensor_D", "Power_P", "Regulator_L", "Memory", "Driver")):
            t = max(abs(v) for v in ys) - 1.2
            rp, vp = (x - 2.5, y - t, "right"), (x - 2.5, y + t, "right")
        if libid.startswith("Mechanical"): rp, vp = (x, y - 3.6, ""), (x, y + 3.6, "")
        if libid.startswith("Connector:Test"): rp, vp = (x, y - 7.2, ""), (x, y - 5.2, "")
    flip = {"left": "right", "right": "left"}
    for t, (a, b, j) in ((ref, rp), (val, vp)):
        if power and t == ref: continue
        w = len(t) * 1.15; l = a if j == "left" else a - w if j == "right" else a - w / 2
        soft.append([math.floor(l / 1.27), math.floor(b / 1.27), math.ceil((l + w) / 1.27), math.ceil(b / 1.27)])
    just = lambda j: flip.get(j, j) if rot in (180, 270) else j
    o = f'(symbol (lib_id {q(libid)}) (at {f2(x)} {f2(y)} {rot}) (unit 1) (exclude_from_sim no) (in_bom {"no" if power or val.startswith("M3") or ref[:2] in ("TP", "JP") else "yes"}) (on_board yes) (dnp no) (uuid "{uid("s"+ref)}")'
    o += f'(property "Reference" {q(ref)} (at {f2(rp[0])} {f2(rp[1])} {fa}) {"(hide yes) " if power else ""}{fx(just(rp[2]))})'
    o += f'(property "Value" {q(val)} (at {f2(vp[0])} {f2(vp[1])} {fa}) {fx(just(vp[2]))})'
    for k, v in props.items(): o += f'(property {q(k)} {q(v)} (at {f2(x)} {f2(y)} 0) (hide yes) {fx()})'
    o += "".join(f'(pin "{n}" (uuid "{uid(ref+"."+n)}"))' for n in lp)
    o += f'(instances (project "{NAME}" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))'
    body.append(o)


U = 1.27
gp = lambda v: int(round(v / U))
wpins, blocks = [], []


def place(ref, libid, x, y, rot, nets):
    """register a symbol's pins and body with the wire router"""
    s, lp = lib(libid); a = math.radians(rot); c, sn = round(math.cos(a)), round(math.sin(a))
    T = lambda px, py: (x + px * c - py * sn, y - (px * sn + py * c))
    pts, plen = [], {}
    for u in kids(s, "symbol"):
        for pn in kids(u, "pin"): plen[kids(pn, "number")[0][1].strip('"')] = float(kids(pn, "length")[0][1])
        for g in u:
            if isinstance(g, list) and g[0] in ("rectangle", "polyline", "circle", "arc"):
                r = float(kids(g, "radius")[0][1]) if g[0] == "circle" else 0
                for k in ("start", "end", "mid", "center"):
                    for v in kids(g, k): pts += [T(float(v[1]) - r, float(v[2]) - r), T(float(v[1]) + r, float(v[2]) + r)]
                for v in (kids(kids(g, "pts")[0], "xy") if kids(g, "pts") else []): pts.append(T(float(v[1]), float(v[2])))
    if pts and not libid.startswith(("power", "SST:GNDP")):
        blocks.append([math.ceil(min(q[0] for q in pts) / U - .01), math.ceil(min(q[1] for q in pts) / U - .01),
                       math.floor(max(q[0] for q in pts) / U + .01), math.floor(max(q[1] for q in pts) / U + .01)])
    for n, (px, py, pa) in lp.items():
        X, Y = T(px, py); d = (pa + rot + 180) % 360
        assert abs(X / U - gp(X)) < .01 and abs(Y / U - gp(Y)) < .01, (ref, n, X, Y)
        for t in range(1, int(plen[n] / U + .01)): 
            q0 = gp(X) - t * {0: 1, 180: -1}.get(d, 0); q1 = gp(Y) - t * {90: -1, 270: 1}.get(d, 0); blocks.append([q0, q1, q0, q1])
        wpins.append(dict(ref=ref, num=n, net=nets.get(n), x=gp(X), y=gp(Y), dir=d // 90))
        if nets.get(n) is None and [X, Y] not in [w for w in ncs]:
            ncs.append([X, Y]); body.append(f'(no_connect (at {f2(X)} {f2(Y)}) (uuid "{uid(ref+"nc"+n)}"))')


ncs = []
for p in parts:
    s, lp = lib(p["sym"]); x, y, rot = p["sch"][0] * G, p["sch"][1] * G, p["sch"][2]
    extra = set(p["nets"]) ^ set(lp)
    assert not extra or p["ref"][0] == "H", (p["ref"], "pin mismatch", extra)
    inst(p["ref"], p["sym"], p["val"], x, y, rot, {"Footprint": p["fp"], "Datasheet": "", "Description": "", "MPN": p["mpn"]}, lp)
    place(p["ref"], p["sym"], x, y, rot, p["nets"])
for i, (n, x, y) in enumerate(FLAGS):
    r = f"#FLG{i+1:02d}"; inst(r, "power:PWR_FLAG", "PWR_FLAG", x * G, y * G, 0, {"Footprint": "", "Datasheet": ""}, None, True)
    place(r, "power:PWR_FLAG", x * G, y * G, 0, {"1": n})
for i, (n, x, y) in enumerate(GROUNDS):
    r, l = f"#PWR{i+1:02d}", "SST:GNDP" if n == "GNDP" else "power:GNDS"
    inst(r, l, n, x * G, y * G, 0, {"Footprint": "", "Datasheet": ""}, None, True); place(r, l, x * G, y * G, 0, {"1": n})

import subprocess
rt = subprocess.run(["node", f"{HERE}/wires.js"], input=json.dumps(dict(nx=332, ny=300, blocks=blocks, soft=soft, pins=wpins)), capture_output=True, text=True)
assert rt.returncode == 0, rt.stderr
rt = json.loads(rt.stdout)
print("wires", len(rt["wires"]), "junctions", len(rt["junctions"]), "NOT WIRED:", rt["fails"])
best = {}
for x1, y1, x2, y2, n in rt["wires"]:
    wire(x1 * U, y1 * U, x2 * U, y2 * U)
    L = abs(x2 - x1) + abs(y2 - y1) + (100 if y1 == y2 else 0); need = 1.0 * len(n) + 1
    if any(a <= min(x1, x2) + need and c >= min(x1, x2) and b <= y1 <= d + 1 for a, b, c, d in soft): L *= .1
    L = L - 100 if (y1 == y2 and abs(x2 - x1) < need) else L
    if n not in ("GNDP", "GNDS") and L > best.get(n, (0,))[0]: best[n] = (L, x1, y1, x2, y2)
for x, y in rt["junctions"]: body.append(f'(junction (at {f2(x*U)} {f2(y*U)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(f"j{x},{y}")}"))')
for n, (L, x1, y1, x2, y2) in best.items():
    if y1 == y2: x, y, d = min(x1, x2) + 0, y1, 0
    else: x, y, d = x1, max(y1, y2), 90
    body.append(f'(label {q(n)} (at {f2(x*U)} {f2(y*U)} {d}) {fx("left bottom")} (uuid "{uid("l"+n)}"))')


def text(t, x, y, sz, col, bold=True):
    body.append(f'(text {q(t)} (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {sz} {sz}){" (bold yes)" if bold else ""} (color {col} 1)) (justify left)) (uuid "{uid("t"+t)}"))')


def rect(x1, y1, x2, y2, col, dash="dash"):
    body.append(f'(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.4) (type {dash}) (color {col} 1)) (fill (type none)) (uuid "{uid(f"r{x1}{y1}{x2}{y2}")}"))')


BL, RD, GR = "0 60 160", "190 0 0", "0 110 60"
rect(14, 14, 160, 290, BL); text("ROBOT SIDE   24 V input, 5 V buck, CAN bus   (GNDP)", 17, 19, 3, BL)
rect(162, 14, 206, 290, RD); text("ISOLATION BARRIER", 163.5, 19, 2.6, RD)
text("8.15 mm minimum creepage and clearance\\non every copper layer.\\nDo not bridge GNDP and GNDS.", 163.5, 27, 1.5, RD, False)
rect(208, 14, 408, 376, GR); text("PATIENT SIDE   3V3, MCU, sensors   (GNDS, floating)", 211, 19, 3, GR)
text("Limit switches and tool ID connector", 211, 277, 2, GR); text("Motor drive   DRV8871, hardware limit 0.32 A", 17, 218, 2, BL)
text("Temperature sensor, calibration and serial number memory", 290, 372, 2, GR)

page = '(paper "A2")'
sch = f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") {page}\n'
sch += '(title_block (title "Smart Surgical Toolhead") (date "2026-12-23") (rev "B") (company "DRAFT - not verified for patient use") (comment 1 "45 x 35 mm, 4 layers, 2 MOPP isolation target at 250 VRMS") (comment 2 "Adapted from Gripper Smart Sensor and Toolhead Board rev B"))\n'
sch += "(lib_symbols\n" + "\n".join(dump(v[0]) for v in cache.values()) + "\n)\n" + "\n".join(body)
sch += '\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n'
open(f"{OUT}/{NAME}.kicad_sch", "w", encoding="utf8", newline="\n").write(sch)

# ---- project settings: net classes and fabrication limits
nm = lambda n: n if n in ("GNDP", "GNDS") else "/" + n
allnets = sorted({v for p in parts for v in p["nets"].values() if v})
cls = lambda n: ("ROBOT" if n in ROBOT_NETS else "PATIENT") + ("_PWR" if n in POWER_NETS else "")
pat = [{"netclass": cls(n), "pattern": nm(n)} for n in allnets]
pat += [{"netclass": "ROBOT", "pattern": f"unconnected-({r}-*"} for r in ("J1", "U1", "U2")]
pat += [{"netclass": "PATIENT", "pattern": f"unconnected-({r}-*"} for r in ("U4", "U5", "U6", "U7", "U8", "U10", "U13")]


def nc(name, tw, pr, col="rgba(0, 0, 0, 0.000)"):
    return dict(bus_width=12, clearance=0.15, diff_pair_gap=0.2, diff_pair_via_gap=0.25, diff_pair_width=0.2, line_style=0, microvia_diameter=0.3,
                microvia_drill=0.1, name=name, pcb_color=col, priority=pr, schematic_color=col, track_width=tw, via_diameter=0.5, via_drill=0.25, wire_width=6)


pro = {"board": {"design_settings": {"defaults": {}, "rules": {
        "min_clearance": 0.127, "min_connection": 0.1, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25,
        "min_silk_clearance": 0.0, "min_text_height": 0.6, "min_text_thickness": 0.08, "min_through_hole_diameter": 0.2, "min_track_width": 0.127,
        "min_via_annular_width": 0.1, "min_via_diameter": 0.45, "min_resolved_spokes": 1, "solder_mask_to_copper_clearance": 0.0}}},
       "meta": {"filename": f"{NAME}.kicad_pro", "version": 3},
       "net_settings": {"classes": [nc("Default", 0.15, 2147483647), nc("ROBOT", 0.2, 0), nc("ROBOT_PWR", 0.4, 1), nc("PATIENT", 0.15, 2), nc("PATIENT_PWR", 0.25, 3)],
                        "meta": {"version": 4}, "netclass_patterns": pat},
       "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}, "sheets": [[ROOT, "Root"]]}
json.dump(pro, open(f"{OUT}/{NAME}.kicad_pro", "w"), indent=2)
A = "(A.NetClass == 'ROBOT' || A.NetClass == 'ROBOT_PWR') && (B.NetClass == 'PATIENT' || B.NetClass == 'PATIENT_PWR')"
open(f"{OUT}/{NAME}.kicad_dru", "w", newline="\n").write(f'''(version 1)
# 2 MOPP at 250 VRMS working voltage: 8 mm creepage. The barrier has no slots, so surface creepage
# is never shorter than this same-layer clearance. verify_barrier.py measures it independently.
(rule "Isolation_clearance_8mm"
  (constraint clearance (min 8mm))
  (condition "{A}"))
''')
json.dump({"nets": allnets}, open(f"{HERE}/nets.json", "w"))
print("parts", len(parts), "nets", len(allnets))
