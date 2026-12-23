# cable wiring diagram; every pin/net pair is checked against the finished board (build/connectors.json)
import json, pymupdf as fitz
J = json.load(open('build/connectors.json'))
W, H = 1700, 1240
doc = fitz.open(); pg = doc.new_page(width=W, height=H)
F = {'r': fitz.Font(fontfile='C:/Windows/Fonts/segoeui.ttf'), 'b': fitz.Font(fontfile='C:/Windows/Fonts/segoeuib.ttf')}
for k in F: pg.insert_font(fontname='f'+k, fontfile='C:/Windows/Fonts/segoeui%s.ttf' % ('b' if k == 'b' else ''))
def c(h): return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4))
INK, GREY = c('1d2733'), c('5a6673')
ROB, PAT = c('b4510a'), c('14609c'); ROBF, PATF = c('fdf1e7'), c('e9f3fb')
COL = {'red': c('d62828'), 'black': c('1a1a1a'), 'yellow': c('c99700'), 'green': c('2a9145'), 'blue': c('1f6fd1'), 'white': c('9aa3ad'), 'orange': c('e8730c')}
def T(x, y, s, sz=14, f='r', col=INK, al=0, maxw=None):
    w = F[f].text_length(s, sz)
    if maxw: assert w <= maxw, (s, w, maxw)
    x0 = x - (w if al == 2 else w/2 if al == 1 else 0)
    assert 10 <= x0 and x0+w <= W-10, s
    pg.insert_text((x0, y), s, fontsize=sz, fontname='f'+f, color=col)
def box(x, y, w, h, col, fill, lw=1.5): pg.draw_rect(fitz.Rect(x, y, x+w, y+h), color=col, fill=fill, width=lw, radius=min(.04, 8/min(w, h)) if min(w,h) > 20 else None)
def wire(pts, name, w=3):
    if name == 'white':
        pg.draw_polyline(pts, color=c('6d7782'), width=w+1.6); pg.draw_polyline(pts, color=(1, 1, 1), width=w-.4)
    else:
        pg.draw_polyline(pts, color=(1, 1, 1), width=w+2); pg.draw_polyline(pts, color=COL[name], width=w)
def dot(x, y, col=INK, r=4): pg.draw_circle((x, y), r, color=(1, 1, 1), fill=col, width=1)

T(40, 48, 'Smart Surgical Toolhead Rev B: cable wiring', 27, 'b')
T(40, 74, 'Pin numbers are as seen looking at the board, not at the cable plug. Wire colours are suggestions; the pin numbers are what matters.', 14.5, col=GREY)
box(1290, 28, 16, 16, ROB, ROBF); T(1314, 41, 'Robot side (24 V ground)', 14, 'b', ROB)
box(1290, 54, 16, 16, PAT, PATF); T(1314, 67, 'Patient side (isolated ground)', 14, 'b', PAT)

# board pictures, cropped from the KiCad renders (925 x 720 px = 45 x 35 mm)
PXMM = 925/45.0
def board(img, x, y, w):
    s = w/45.0; pm = fitz.Pixmap(img); k = pm.width/1175 if False else 1
    src = fitz.open(img); d = fitz.open('pdf', src.convert_to_pdf()); r = d[0].rect; z = r.width/pm.width
    clip = fitz.Rect(125*z, 104*z, 1051*z, 825*z)
    pg.show_pdf_page(fitz.Rect(x, y, x+w, y+w*721/926), d, 0, clip=clip)
    return s
BX, BY, BW = 585, 190, 530; S = board('images/top.png', BX, BY, BW)
CX, CY, CW = 585, 762, 430; S2 = board('images/bottom.png', CX, CY, CW)
T(BX+BW/2, 128, 'TOP of the board', 16, 'b', al=1)
T(CX, 745, 'BOTTOM of the board (turned over)', 16, 'b')
def top(r, p): n, x, y = J[r][p]; return BX+x*S, BY+y*S
def bot(r, p): n, x, y = J[r][p]; return CX+(45.1-x)*S2, CY+y*S2

RH = 27
def table(ref, title, rows, x, y, w, dom, side, sub):
    """rows: pin, net, label, colour. Returns wire landing points on the board-facing edge, and the outer edge"""
    col, fill = (ROB, ROBF) if dom == 'r' else (PAT, PATF); h = 52+RH*len(rows)+6
    box(x, y, w, h, col, fill); T(x+12, y+22, f'{ref}  {title}', 16.5, 'b', col, maxw=w-20); T(x+12, y+41, sub, 12, col=GREY, maxw=w-20)
    L = {}
    for i, (p, net, lab, cn) in enumerate(rows):
        got = J[ref][p][0]; assert got == net or (net == 'NC' and got.startswith('unconnected')), (ref, p, net, got)
        yy = y+52+RH*i+RH/2
        pg.draw_line((x+1, yy-RH/2), (x+w-1, yy-RH/2), color=c('cfd8e0'), width=.7)
        pg.draw_rect(fitz.Rect(x+10, yy-9, x+32, yy+9), color=None, fill=col if cn else c('aab3bc')); T(x+21, yy+5, p, 13.5, 'b', (1, 1, 1), 1)
        T(x+42, yy+5, lab, 13.5, col=INK if cn else GREY, maxw=w-50 if not cn else w-105)
        if cn: T(x+w-10, yy+5, cn, 12, col=GREY, al=2)
        L[p] = yy
    assert {r[0] for r in rows} == set(J[ref]), ref
    return L, y+h
def pinno(x, y, p, dx, dy): 
    pg.draw_circle((x+dx, y+dy), 7.5, color=INK, fill=(1, 1, 1), width=.8); T(x+dx, y+dy+3.6, p, 10.5, 'b', al=1)

# ---- J1 (left)
rows = [('8', 'GNDP', '24 V ground', 'black'), ('4', 'VIN_RAW', '+24 V', 'red'), ('7', 'GNDP', '24 V ground', 'black'), ('3', 'VIN_RAW', '+24 V', 'red'),
        ('6', 'NC', 'leave empty', None), ('2', 'CAN_L', 'CAN low', 'green'), ('5', 'GNDP', 'CAN ground', 'black'), ('1', 'CAN_H', 'CAN high', 'yellow')]
tx, tw = 265, 225
L, e = table('J1', '24 V and CAN', rows, tx, 235, tw, 'r', 'L', 'Molex Micro-Fit 3.0, 8 pins')
for i, (p, n, l, cn) in enumerate(rows):
    if not cn: continue
    x, y = top('J1', p); inner = int(p) > 4
    ye = y-S*1.5 if inner else y
    mid = 520+ (0)
    pts = [(tx+tw, L[p]), (tx+tw+18, L[p]), (565, ye)] + ([(x-9, ye), (x, y)] if inner else [(x, y)])
    wire(pts, cn); dot(x, y)
for p in '12345678':
    if p == '6': continue
    x, y = top('J1', p); pinno(x, y, p, 13, 0) if int(p) > 4 else pinno(x, y, p, 13, 8)
def dev(x, y, w, h, t, lines, dom):
    col, fill = (ROB, ROBF) if dom == 'r' else (PAT, PATF); box(x, y, w, h, col, (1, 1, 1), 2); T(x+w/2, y+24, t, 15, 'b', col, 1, maxw=w-8)
    for i, s in enumerate(lines): T(x+w/2, y+44+17*i, s, 12.2, col=GREY, al=1, maxw=w-8)
dev(30, 262, 165, 140, '24 V DC supply', ['24 V, 1 A or more', '26 V maximum', 'use both + pins and', 'both ground pins'], 'r')
dev(30, 425, 165, 110, 'CAN controller', ['500 kbit/s', 'twist pins 1 and 2', 'together'], 'r')
for p in ('8', '4', '7', '3'): wire([(195, L[p]), (tx, L[p])], dict((r[0], r[3]) for r in rows)[p])
for p in ('2', '5', '1'): wire([(195, L[p]), (tx, L[p])], dict((r[0], r[3]) for r in rows)[p])
T(30, 562, 'JP1 (next to J1): bridge it with solder only if this', 13, col=INK); T(30, 580, 'board is at the end of the CAN line. It adds 120 ohm.', 13)

# ---- J3 (top, runs right)
rx, rw, dx, dw = 1185, 235, 1482, 188
r3 = [('4', 'GNDS', 'excitation −', 'black'), ('3', 'LC_SN', 'signal −', 'white'), ('2', 'LC_SP', 'signal +', 'green'), ('1', 'AVDD', 'excitation + (3.0 V)', 'red')]
L3, e3 = table('J3', 'Load cell', r3, rx, 100, rw, 'p', 'R', 'JST GH, 4 pins')
for i, (p, n, l, cn) in enumerate(r3):
    x, y = top('J3', p); wire([(x, y), (x, 158+i*7), (1140-0, 158+i*7), (1168, L3[p]), (rx, L3[p])], cn); dot(x, y)
    pinno(x, y, p, 0, 13); wire([(rx+rw, L3[p]), (dx, L3[p])], cn)
dev(dx, 118, dw, 142, 'Force sensor', ['4-wire bridge', '350 ohm or more'], 'p')
T(dx+8, L3['1']+5, 'E+', 13, 'b'); T(dx+8, L3['2']+5, 'S+', 13, 'b'); T(dx+8, L3['3']+5, 'S−', 13, 'b'); T(dx+8, L3['4']+5+3, 'E−', 13, 'b')

# ---- J2 (right)
r2 = [('4', 'GNDS', 'common (ground)', 'black'), ('3', 'LIM2_IN', 'limit switch 2', 'blue'), ('2', 'LIM1_IN', 'limit switch 1', 'yellow'), ('1', '+3V3', '3.3 V, not needed', None)]
L2, e2 = table('J2', 'Limit switches', r2, rx, 330, rw, 'p', 'R', 'JST GH, 4 pins')
for i, (p, n, l, cn) in enumerate(r2):
    x, y = top('J2', p); pinno(x, y, p, -17, 0)
    if cn: wire([(x, y), (BX+BW+12, y), (1168, L2[p]), (rx, L2[p])], cn); dot(x, y)
dev(dx, 330, dw, 172, 'Two limit switches', [], 'p')
T(dx+dw/2, 372, 'normally closed (NC)', 12.2, col=GREY, al=1)
# common rail on the right, contacts drawn closed
rail = dx+dw-22; yc = L2['4']
wire([(rx+rw, yc), (dx+0, yc), (rail, yc), (rail, L2['2']+22)], 'black')
for p, nme, yy in (('3', '2', L2['3']), ('2', '1', L2['2']+22)):
    cn = 'blue' if p == '3' else 'yellow'
    wire([(rx+rw, L2[p]), (dx+18 if p == '2' else dx+58, L2[p])]+([(dx+18, yy), (dx+58, yy)] if p == '2' else []), cn)
    pg.draw_line((dx+58, yy), (dx+112, yy-5), color=INK, width=3); pg.draw_line((dx+108, yy-10), (dx+108, yy), color=INK, width=2)
    wire([(dx+108, yy), (rail, yy)], 'black'); dot(dx+58, yy); dot(dx+108, yy); dot(rail, yy)
    T(dx+82, yy+17, 'switch '+nme, 12, 'b', al=1)

# ---- J5 (bottom edge, runs right)
r5 = [('4', 'I2C_SCL', 'SCL (clock)', 'yellow'), ('3', 'I2C_SDA', 'SDA (data)', 'blue'), ('2', '+3V3', '3.3 V', 'red'), ('1', 'GNDS', 'ground', 'black')]
L5, e5 = table('J5', 'Tool ID', r5, rx, 555, rw, 'p', 'R', 'JST GH, 4 pins')
yb = BY+BW*721/926
for i, (p, n, l, cn) in enumerate(r5):
    x, y = top('J5', p); wire([(x, y), (x, yb+14+i*8), (1140, yb+14+i*8), (1168, L5[p]), (rx, L5[p])], cn); dot(x, y); pinno(x, y, p, 0, -13)
    wire([(rx+rw, L5[p]), (dx, L5[p])], cn)
dev(dx, 555, dw, 166, 'Tool ID chip', ['optional, 3.3 V I2C', 'address 0x51 to 0x57', 'not 0x50 (in use)', 'short cable'], 'p')

# ---- J4 (bottom view, runs right)
r4 = [('2', 'MOT_B', 'motor −', 'black'), ('1', 'MOT_A', 'motor +', 'red')]
L4, e4 = table('J4', 'Motor', r4, rx, 985, rw, 'r', 'R', 'JST GH, 2 pins, under the board')
yb2 = CY+CW*721/926
for i, (p, n, l, cn) in enumerate(r4):
    x, y = bot('J4', p); wire([(x, y), (x, yb2+14+i*9), (1120, yb2+14+i*9), (1160, L4[p]), (rx, L4[p])], cn); dot(x, y); pinno(x, y, p, 9 if p == '2' else -9, -12)
    wire([(rx+rw, L4[p]), (dx, L4[p])], cn)
dev(dx, 960, dw, 137, 'Brushed DC motor', ['24 V, less than 0.3 A', '', '', 'swap the two wires if it', 'runs the wrong way'][:2], 'r')
T(dx+dw/2, 1064, 'M', 26, 'b', ROB, 1); pg.draw_circle((dx+dw/2, 1054), 22, color=ROB, width=2)
T(rx, 1118, 'Swap the two motor wires if a positive command does', 13); T(rx, 1135, 'not move toward limit switch 1. The limit switches', 13); T(rx, 1152, 'only stop the motor when this direction is right.', 13)

# ---- plugs
box(rx, 755, dx+dw-rx, 178, c('aab3bc'), c('f7f9fa')); T(rx+14, 779, 'Parts for the cable ends', 16, 'b')
for i, (a, b) in enumerate([('J1', 'Molex 43025-0800 housing, 43030 contacts, 20 to 24 AWG'), ('J2, J3, J5', 'JST GHR-04V-S housing, SSHL-002T-P0.2 contacts'),
                            ('J4', 'JST GHR-02V-S housing, SSHL-002T-P0.2 contacts'), ('JST wire', '26 to 30 AWG (use 26 for the motor)')]):
    T(rx+14, 805+24*i, a, 13.5, 'b'); T(rx+92, 805+24*i, b, 13.5, maxw=dx+dw-rx-100)
T(rx+14, 911, 'Check part numbers and fit in the makers’ catalogues before ordering.', 12.5, col=GREY)

# ---- programming pads + safety
box(30, 762, 505, 142, PAT, PATF); T(44, 786, 'Programming pads (ST-LINK, on the bottom)', 16, 'b', PAT)
for i, (a, b) in enumerate([('DIO', 'SWDIO'), ('CLK', 'SWCLK'), ('RST', 'NRST'), ('GND', 'GND'), ('3V3', 'VTref (sense only)')]):
    xx = 44+(i % 3)*150; yy = 812+(i//3)*24; T(xx, yy, a, 13.5, 'b'); T(xx+36, yy, '→ '+b, 13.5)
T(44, 864, 'Power the board from 24 V, not from the ST-LINK.', 13); T(44, 884, 'Bench use only: it links the isolated side to the computer’s ground.', 13, 'b')
RED = c('b3151f'); box(30, 925, 505, 232, RED, c('fdeeee'), 2); T(44, 951, 'Before switching on', 16, 'b', RED)
for i, s in enumerate(['1. Never join the two grounds. J1 and J4 are on the robot side; J2, J3 and J5', '    are on the patient side. That includes cable shields and metal brackets.',
     '2. Keep robot cables and patient cables apart, at least 8 mm.', '3. Fit insulated screws in the two holes on the patient side (H3, H4).',
     '4. Use a meter to check +24 V and ground on J1 before plugging in.', '5. First test: motor unplugged, supply limited to 0.2 A.', '6. There is no hardware emergency stop. Add a switch that cuts the 24 V.',
     'Draft for bench testing. Not for use on patients.']):
    T(44, 976+22.5*i, s, 13.3, 'b' if i == 7 else 'r', maxw=485)
T(40, 1205, 'Pins and signals read from the finished board file. The board and cables have not been built or tested.', 12.5, col=GREY)
doc.set_metadata({'title': 'Smart Surgical Toolhead Rev B: cable wiring'}); doc.subset_fonts()
doc.save('wiring/cable_wiring.pdf', deflate=True, garbage=4); pg.get_pixmap(dpi=130).save('wiring/cable_wiring.png'); print('ok: all pins match the board')
