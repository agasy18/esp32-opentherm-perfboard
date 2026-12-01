"""Hand-placed, easy-to-read circuit diagram (real wires, no net labels to chase).

Writes docs/circuit.svg and docs/circuit.png. Connections follow netlist.py;
the part list below is checked against it so the picture can't drift.
"""
import math, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from netlist import PARTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1880, 780
o = []
INK, PART = "#222", "#1a3a8a"

def line(*pts, w=2, c=INK, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}"{d}/>')

def hopline(y, x0, x1, hops):
    """horizontal wire that jumps (small arc) over vertical wires at x in hops"""
    d = f"M{x0},{y}"
    for hx in sorted(hops):
        d += f" L{hx-8},{y} A8,8 0 0,1 {hx+8},{y}"
    d += f" L{x1},{y}"
    o.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2"/>')

def dot(x, y):
    o.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{INK}"/>')

def text(x, y, s, size=14, anchor="start", c=INK, bold=False, italic=False):
    st = (' font-weight="bold"' if bold else "") + (' font-style="italic"' if italic else "")
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{c}"{st}>{s}</text>')

def two(kind, p1, p2, ref, val, side=1, lab=None):
    """two-terminal part between p1 and p2; diodes point from p1 (anode) to p2 (cathode)"""
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1)
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    h = 25
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    line((x1, y1), (mx - ux * h, my - uy * h))
    line((mx + ux * h, my + uy * h), (x2, y2))
    g = [f'<g transform="translate({mx},{my}) rotate({ang})" stroke="{PART}" stroke-width="2.2" fill="#fff">']
    tri = '<polygon points="-12,-12 -12,12 12,0"/>'
    lead = f'<line x1="-25" y1="0" x2="25" y2="0"/>'
    if kind == "R":
        g.append('<rect x="-25" y="-9" width="50" height="18"/>')
    elif kind == "PTC":
        g.append('<rect x="-25" y="-9" width="50" height="18"/><polyline fill="none" points="-32,16 -22,16 24,-16"/>')
    elif kind == "D":
        g.append(lead + tri + '<line x1="12" y1="-12" x2="12" y2="12"/>')
    elif kind == "Z":
        g.append(lead + tri + '<polyline fill="none" points="6,-16 12,-12 12,12 18,16"/>')
    elif kind == "LED":
        g.append(lead + tri + '<line x1="12" y1="-12" x2="12" y2="12"/>'
                 '<g fill="none"><polyline points="0,-16 10,-30"/><polyline points="6,-16 16,-30"/>'
                 '<polyline points="4,-30 10,-30 9,-24"/><polyline points="10,-30 16,-30 15,-24"/></g>')
    elif kind == "TVS":
        g.append(lead + '<polygon points="-22,-12 -22,12 0,0"/><polygon points="22,-12 22,12 0,0"/>'
                 '<polyline fill="none" points="-6,-16 0,-12 0,12 6,16"/>')
    g.append("</g>")
    o.extend(g)
    nx, ny = -uy * side, ux * side          # normal
    off = 30
    tx, ty = mx + nx * off, my + ny * off
    anchor = "start" if nx > 0.5 else "end" if nx < -0.5 else "middle"
    if abs(ny) > 0.5:
        ty += 4 if ny > 0 else -18
    text(tx, ty, ref, 14, anchor, bold=True)
    text(tx, ty + 16, val, 13, anchor)
    if lab:
        text(tx, ty + 31, lab, 11, anchor, c="#666", italic=True)

def gnd(x, y):
    line((x, y), (x, y + 12))
    line((x - 12, y + 12), (x + 12, y + 12)); line((x - 8, y + 17), (x + 8, y + 17)); line((x - 4, y + 22), (x + 4, y + 22))

def tp(x, y, up, ref):
    yy = y - 22 if up else y + 22
    line((x, y), (x, yy + (6 if up else -6)))
    o.append(f'<circle cx="{x}" cy="{yy}" r="6" fill="#fff" stroke="#c00" stroke-width="2.2"/>')
    text(x + 10, yy + 5, ref, 13, c="#c00", bold=True)

def opto(x0, y0, y1, led_right, ref, val, pins):
    """box from x0..x0+160, pins at y0 (top) and y1 (bottom) on both sides"""
    x1 = x0 + 160
    o.append(f'<rect x="{x0+15}" y="{y0-30}" width="130" height="{y1-y0+60}" rx="6" fill="#fffbe6" stroke="{PART}" stroke-width="2.2"/>')
    lx = x1 - 45 if led_right else x0 + 45      # LED column
    tx = x0 + 50 if led_right else x1 - 50      # transistor bar
    s = -1 if led_right else 1                   # transistor leads go away from LED
    ledx_pin, trx_pin = (x1, x0) if led_right else (x0, x1)
    # LED (anode top -> cathode bottom)
    line((ledx_pin, y0), (lx, y0), (lx, (y0 + y1) / 2 - 12))
    line((lx, (y0 + y1) / 2 + 12), (lx, y1), (ledx_pin, y1))
    ym = (y0 + y1) / 2
    o.append(f'<polygon points="{lx-11},{ym-11} {lx+11},{ym-11} {lx},{ym+11}" fill="#fff" stroke="{PART}" stroke-width="2.2"/>')
    line((lx - 11, ym + 11), (lx + 11, ym + 11), c=PART, w=2.2)
    # light arrows towards transistor
    for dy in (-6, 6):
        ax0, ax1 = lx - 16 * (1 if led_right else -1), tx + 14 * (1 if led_right else -1)
        line((ax0, ym + dy), (ax1, ym + dy), c="#d08000", w=1.6)
        line((ax1 + 6 * (1 if led_right else -1), ym + dy - 4), (ax1, ym + dy), (ax1 + 6 * (1 if led_right else -1), ym + dy + 4), c="#d08000", w=1.6)
    # phototransistor
    line((tx, ym - 18), (tx, ym + 18), c=PART, w=3)
    cx = tx + s * 22
    line((tx, ym - 8), (cx, y0 + 6), (cx, y0), (trx_pin, y0))
    line((tx, ym + 8), (cx, y1 - 6), (cx, y1), (trx_pin, y1))
    # emitter arrow (NPN, pointing out)
    ex, ey = cx, y1 - 6
    a = math.atan2(ey - (ym + 8), ex - tx)
    for da in (2.6, -2.6):
        line((ex, ey), (ex + 9 * math.cos(a + da), ey + 9 * math.sin(a + da)), w=2)
    text((x0 + x1) / 2, y0 - 38, f"{ref}", 15, "middle", bold=True)
    text((x0 + x1) / 2, y1 + 50, val, 13, "middle")
    for (px, py, n) in pins:
        text(px + (-6 if px == x0 else 6), py - 6, n, 11, "end" if px == x0 else "start", c="#a00")

# ------------------------------------------------------------------ background
ISO = 1080
o.append(f'<rect width="{W}" height="{H}" fill="#fff"/>')
o.append(f'<rect x="20" y="60" width="{ISO-20}" height="660" rx="10" fill="#fff4e8"/>')
o.append(f'<rect x="{ISO}" y="60" width="{W-ISO-20}" height="660" rx="10" fill="#eaf2fd"/>')
line((ISO, 70), (ISO, 712), c="#c00", w=2.5, dash="10,7")
text(40, 88, "BOILER SIDE (isolated)", 17, c="#b04000", bold=True)
text(ISO + 20, 88, "ESP32 SIDE", 17, c="#1f4fa0", bold=True)
text(ISO, 740, "isolation gap: only U1 and U2 cross it", 13, "middle", c="#c00", bold=True)
text(W / 2, 36, "OpenTherm adapter – circuit diagram", 22, "middle", bold=True)

# ------------------------------------------------------------------ boiler input + bridge
OT1, OT2 = 300, 420
VBP, VBM = 120, 640
BA, BB = 260, 340            # bridge columns
o.append(f'<rect x="38" y="{OT1-16}" width="26" height="{OT2-OT1+32}" rx="3" fill="#2f7fd6" stroke="#174a85"/>')
for y in (OT1, OT2):
    o.append(f'<circle cx="51" cy="{y}" r="7" fill="#cfd8e3" stroke="#334"/>')
text(51, OT2 + 42, "J1", 14, "middle", bold=True)
text(51, OT2 + 58, "to boiler", 12, "middle")
text(51, OT2 + 72, "OpenTherm", 12, "middle")
text(51, OT2 + 86, "(either way)", 11, "middle", c="#666")
line((64, OT1), (BA, OT1))
two("D", (BA, OT1), (BA, VBP), "D1", "1N4148", side=-1)
two("D", (BA, VBM), (BA, OT1), "D3", "1N4148", side=-1)
dot(BA, OT1)
hopline(OT2, 64, BB, [BA])
two("D", (BB, OT2), (BB, VBP), "D2", "1N4148", side=1)
two("D", (BB, VBM), (BB, OT2), "D4", "1N4148", side=1)
dot(BB, OT2)
text(232, 575, "bridge:", 11, "end", c="#666", italic=True)
text(232, 589, "polarity", 11, "end", c="#666", italic=True)
text(232, 603, "doesn't matter", 11, "end", c="#666", italic=True)
text(BA + 8, OT1 - 6, "OT1", 11, c="#666"); text(BB + 8, OT2 - 6, "OT2", 11, c="#666")

# rails
QX, R1X, D5X, D6X, D7X = 600, 700, 470, 780, 880
OX = 1000                    # optocoupler left pin column
RET = 960                    # U2 pin 2 return to VB-
line((BA, VBP), (R1X, VBP), w=2.5)
line((BA, VBM), (RET, VBM), w=2.5)
dot(BB, VBP)
text(BA + 10, VBP - 10, "VB+", 13, c="#c00", bold=True)
text(BA + 10, VBM + 22, "VB−", 13, c="#c00", bold=True)
tp(420, VBP, True, "TP1"); dot(420, VBP)
tp(540, VBM, False, "TP2"); dot(540, VBM)

# ------------------------------------------------------------------ Q1 voltage clamp (base on the right)
qcx, qcy = QX + 12, 230
o.append(f'<circle cx="{qcx}" cy="{qcy}" r="30" fill="#fff" stroke="{PART}" stroke-width="2.2"/>')
bx = qcx + 10
line((bx, qcy - 16), (bx, qcy + 16), c=PART, w=3.5)
line((bx, qcy), (R1X, qcy))                       # base -> NODE_B
line((bx, qcy - 8), (QX, qcy - 22), (QX, VBP))    # emitter up
line((bx, qcy + 8), (QX, qcy + 22), (QX, 380))    # collector down
dot(QX, VBP)
a = math.atan2((qcy - 8) - (qcy - 22), bx - QX)   # PNP arrow on emitter, pointing in
ax, ay = bx - 6 * math.cos(a), qcy - 8 - 6 * math.sin(a)
for da in (2.6, -2.6):
    line((ax, ay), (ax + 10 * math.cos(a + da), ay + 10 * math.sin(a + da)), w=2.2)
text(QX - 34, qcy - 4, "Q1", 15, "end", bold=True)
text(QX - 34, qcy + 13, "2N3906", 13, "end")
text(QX - 34, qcy + 28, "(PNP)", 11, "end", c="#666")
text(QX - 8, qcy - 30, "E", 11, "end", c="#a00"); text(QX - 8, qcy + 40, "C", 11, "end", c="#a00"); text(bx + 8, qcy - 6, "B", 11, c="#a00")

# NODE_B: R1 from VB+, D6 to VB-, U1 collector
two("R", (R1X, VBP), (R1X, qcy), "R1", "330 Ω", side=-1)
line((R1X, qcy), (OX, qcy))
dot(R1X, qcy)
two("Z", (D6X, 440), (D6X, qcy), "D6", "zener 15 V", side=-1)
line((D6X, 440), (D6X, VBM)); dot(D6X, qcy); dot(D6X, VBM)
text(R1X + 10, qcy - 8, "NODE_B", 11, c="#666")
# U1 emitter -> D7 -> VB-
line((OX, 300), (D7X, 300))
two("Z", (D7X, 440), (D7X, 300), "D7", "zener 4.3 V", side=1)
line((D7X, 440), (D7X, VBM)); dot(D7X, VBM)

# NODE_C / NODE_D: D5, R2, R3
dot(QX, 380)
line((QX, 380), (D5X, 380))
two("Z", (D5X, VBM), (D5X, 380), "D5", "zener 4.7 V", side=1)
dot(D5X, VBM)
two("R", (QX, 380), (QX, 500), "R2", "220 Ω", side=-1)
two("R", (QX, 500), (QX, VBM), "R3", "100 Ω", side=-1)
dot(QX, 500); dot(QX, VBM)
hopline(500, QX, OX, [D6X, D7X])
line((OX, 560), (RET, 560), (RET, VBM))

text(560, 690, "Q1 + R1 + D6 hold the line at ~15–17 V; U1 pulls it down to send;", 12, "middle", c="#666", italic=True)
text(560, 706, "the boiler's reply current flows through R2/R3 and lights U2", 12, "middle", c="#666", italic=True)

# ------------------------------------------------------------------ optocouplers
X1 = OX + 160
opto(OX, 230, 300, True, "U1  PC817 (send)", "", [(OX, 230, "4"), (OX, 300, "3"), (X1, 230, "1"), (X1, 300, "2")])
opto(OX, 500, 560, False, "U2  PC817 (receive)", "", [(OX, 500, "1"), (OX, 560, "2"), (X1, 500, "4"), (X1, 560, "3")])

# ------------------------------------------------------------------ ESP32 side
EX = W - 170
o.append(f'<rect x="{EX}" y="170" width="130" height="470" rx="8" fill="#2b2f3a" stroke="#111"/>')
text(EX + 65, 450, "ESP32", 20, "middle", c="#fff", bold=True)
text(EX + 65, 472, "DevKit", 14, "middle", c="#ccd")
for y, n in ((230, "D22"), (380, "D18"), (500, "3V3"), (560, "D21"), (610, "GND")):
    o.append(f'<rect x="{EX-6}" y="{y-5}" width="12" height="10" fill="#e8c000"/>')
    text(EX + 12, y + 5, n, 13, c="#fff", bold=True)
text(EX - 10, 220, "GPIO22 = send", 12, "end", c="#1f4fa0")
text(EX - 10, 552, "GPIO21 = receive", 12, "end", c="#1f4fa0")

two("R", (X1, 230), (X1 + 140, 230), "R4", "330 Ω", side=-1)
line((X1 + 140, 230), (EX, 230))
line((X1, 300), (X1 + 50, 300)); gnd(X1 + 50, 300)
L1 = X1 + 250
dot(L1, 230)
two("R", (L1, 230), (L1, 340), "R6", "1 kΩ", side=1)
two("LED", (L1, 340), (L1, 440), "LED1", "green", side=1, lab="blinks when sending")
gnd(L1, 440)
line((X1, 500), (EX, 500))
line((X1, 560), (EX, 560))
R5X, R7X = X1 + 100, X1 + 290
dot(R5X, 560)
two("R", (R5X, 560), (R5X, 660), "R5", "1.5 kΩ", side=-1)
gnd(R5X, 660)
dot(R7X, 560)
two("R", (R7X, 560), (R7X, 620), "R7", "2.2 kΩ", side=1)
two("LED", (R7X, 620), (R7X, 690), "LED2", "yellow", side=1, lab="blinks on reply")
gnd(R7X, 690)
line((EX, 610), (EX - 40, 610)); gnd(EX - 40, 610)
# DS18B20 on GPIO18 with 2.4k pull-up to 3V3
SX = EX - 160                # sensor body (flat face to the right, DQ pin)
RX = EX - 70                 # pull-up column
line((EX, 380), (SX + 20, 380))
dot(RX, 380)
two("R", (RX, 500), (RX, 380), "R8", "2.4 kΩ", side=1)
dot(RX, 500)
o.append(f'<path d="M{SX},{352} A 30 28 0 0 0 {SX},{408} Z" fill="#1d1d1d" stroke="#000"/>')
line((SX, 352), (SX, 408), c="#bbb", w=3)
text(SX - 14, 385, "U3", 12, "middle", c="#fff", bold=True)
text(SX + 18, 374, "DQ", 10, c="#a00")
line((SX - 14, 352), (SX - 14, 320)); gnd(SX - 14, 320)
text(SX - 20, 340, "GND", 10, "end", c="#a00")
line((SX - 14, 408), (SX - 14, 500)); dot(SX - 14, 500)
text(SX - 20, 424, "VDD", 10, "end", c="#a00")
text(SX - 50, 455, "DS18B20", 13, "end", bold=True)
text(SX - 50, 470, "temperature", 11, "end", c="#666")
text(EX - 10, 372, "GPIO18 = sensor", 12, "end", c="#1f4fa0")
text(W - 30, 760, "all ⏚ symbols = ESP32 GND (connected together)", 12, "end", c="#666")

# ------------------------------------------------------------------ check against netlist
drawn = {"J1", "U3", "R8", "D1", "D2", "D3", "D4", "Q1", "R1", "R2", "R3", "D5", "D6", "D7",
         "TP1", "TP2", "U1", "U2", "R4", "R5", "R6", "R7", "LED1", "LED2", "J2", "J3"}
assert drawn == set(PARTS), set(PARTS) ^ drawn
vals = {"R8": "2.4k", "R1": "330", "R2": "220", "R3": "100", "R4": "330", "R5": "1.5k", "R6": "1k", "R7": "2.2k"}
for r, v in vals.items():
    assert PARTS[r][1] == v, (r, PARTS[r][1])

svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">' + "".join(o) + "</svg>"
out = os.path.join(ROOT, "docs", "circuit.svg")
open(out, "w").write(svg)
html = os.path.join(ROOT, "docs", ".circuit.html")
open(html, "w").write(f'<html><body style="margin:0">{svg}</body></html>')
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run([chrome, "--headless=new", "--force-device-scale-factor=2", f"--window-size={W},{H}",
                f"--screenshot={os.path.join(ROOT, 'docs', 'circuit.png')}", "file://" + html],
               capture_output=True)
os.remove(html)
print("wrote docs/circuit.svg, docs/circuit.png")
