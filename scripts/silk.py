# silkscreen: automatic reference placement + functional labels, executed inside board.py
SHOW = ("J", "U", "L", "F", "D", "Y", "TP", "JP")
def bx(b): return [pcbnew.ToMM(b.GetLeft()) - OX, pcbnew.ToMM(b.GetTop()) - OY, pcbnew.ToMM(b.GetRight()) - OX, pcbnew.ToMM(b.GetBottom()) - OY]
hit = lambda a, b, m=.12: a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m
busy = {0: [], 1: []}
for f in fps.values():
    s = int(f.IsFlipped())
    for p in f.Pads():
        for k in (0, 1):
            if p.IsOnLayer(B_ if k else F) or p.GetDrillSize().x: busy[k].append(bx(p.GetBoundingBox()))
    for g in f.GraphicalItems():
        if g.GetLayer() == (pcbnew.B_SilkS if s else pcbnew.F_SilkS) and g.GetClass() == "PCB_SHAPE": busy[s].append(bx(g.GetBoundingBox()))
    r = f.Reference(); r.SetTextSize(VECTOR2I(MM(.7), MM(.7))); r.SetTextThickness(MM(.11)); r.SetTextAngleDegrees(0); r.SetKeepUpright(True)
for x, y in ((3.5, 3.5), (3.5, 31.5), (41.5, 3.5), (41.5, 31.5)):
    for k in (0, 1): busy[k].append([x - 3, y - 3, x + 3, y + 3])
def label(t, x, y, sz, side="T", ang=0):
    text(t, x, y, sz, pcbnew.B_SilkS if side == "B" else pcbnew.F_SilkS, ang)
    n = max(len(l) for l in t.split("\n")) * sz * .95; h = sz * 1.5 * len(t.split("\n"))
    if ang in (90, 270): n, h = h, n
    busy[side == "B"].append([x - n / 2, y - h / 2, x + n / 2, y + h / 2])
# barrier: top strip above and below the two isolators, whole strip on the bottom
label("SMART SURGICAL\nTOOLHEAD  REV B", 21.3, 1.75, .62); label("ROBOT <  > PATIENT", 21.3, 3.9, .6)
label("SMART SURGICAL TOOLHEAD  REV B", 24.0, 17.5, .95, "B", 90)
label("DRAFT - NOT FOR PATIENT USE", 21.6, 17.5, .95, "B", 90)
label("ISOLATION BARRIER - KEEP CLEAR", 19.2, 17.5, .95, "B", 90)
label("24V CAN", 9.55, 19.0, .8, "T", 90)
label("MOTOR", 8.4, 31.6, .7, "B", 90); label("LOAD CELL", 32.5, 2.4, .7); label("TOOL ID", 33.2, 32.6, .7); label("LIMITS", 42.4, 17.4, .7, "T", 90)
for t, x in (("DIO", 28.0), ("CLK", 30.2), ("RST", 32.4)): label(t, x, 31.2, .6, "B")
for t, x in (("3V3", 28.0), ("GND", 30.2)): label(t, x, 33.65, .6, "B")
label("OK", 42.35, 9.0, .6); label("ERR", 42.55, 11.0, .6)
hidden = []
for ref, f in sorted(fps.items(), key=lambda i: (i[0][0] != "U", i[0])):
    r = f.Reference(); s = int(f.IsFlipped())
    if not ref.startswith(SHOW) or ref in ("TP3", "TP4", "TP5", "TP6", "TP7"): r.SetVisible(False); continue
    c = bx(f.GetCourtyard(pcbnew.B_CrtYd if s else pcbnew.F_CrtYd).BBox()); w, h = len(ref) * .62, .85; ok = False
    cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
    cand = [(cx, cy, 0)] if ref in ("L1", "F1", "J3") else []
    for off in (0, .3, .7, 1.2):
        for t in (0, -.25, .25, -.45, .45):
            X, Y = cx + t * (c[2] - c[0]), cy + t * (c[3] - c[1])
            cand += [(X, c[1] - h / 2 - off, 0), (X, c[3] + h / 2 + off, 0), (c[0] - w / 2 - off, Y, 0), (c[2] + w / 2 + off, Y, 0), (c[0] - h / 2 - off, Y, 90), (c[2] + h / 2 + off, Y, 90)]
    for X, Y, a in cand:
        b = [X - w / 2, Y - h / 2, X + w / 2, Y + h / 2] if a == 0 else [X - h / 2, Y - w / 2, X + h / 2, Y + w / 2]
        if b[0] > .5 and b[1] > .5 and b[2] < W - .5 and b[3] < H - .5 and not any(hit(b, o) for o in busy[s]): ok = True; break
    if ok: r.SetPosition(V(X, Y)); r.SetTextAngleDegrees(a); busy[s].append(b)
    else: r.SetVisible(False); hidden.append(ref)
if hidden: print("no room for silkscreen refs:", hidden)
