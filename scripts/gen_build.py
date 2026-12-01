"""Generate BUILD.md (and docs/BUILD.html -> docs/BUILD.pdf) from the layout data."""
import html, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from layout import P, W, JUMPERS, expand, pin_nets, name, COLS, ROWS, COLNAMES, GAP_ROWS, J2_ROW, J3_ROW_A
from netlist import PARTS, nets, BOILER_NETS

ROOT = os.path.join(os.path.dirname(__file__), "..")
holes = pin_nets()
H = lambda ref, pin: name(P[ref]["pins"][pin])

# --- net of every pad that carries solder (a lead or a wire)
pad_net = {}
for h, (ref, pin, net) in holes.items():
    if net or ref not in ("J3",):
        pad_net[h] = net or f"(unused {ref}.{pin})"
for net, poly in W:
    for h in expand(poly):
        pad_net.setdefault(h, net)
for net, a, b in JUMPERS:
    pad_net.setdefault(a, net); pad_net.setdefault(b, net)

jumper_desc = ", ".join(f"{n}: {name(a)}→{name(b)}" for n, a, b in JUMPERS)
risky = []
for (c, r), n in sorted(pad_net.items()):
    for dc, dr in ((1, 0), (0, 1)):
        o = (c + dc, r + dr)
        if o in pad_net and pad_net[o] != n:
            a, b = n, pad_net[o]
            if a.startswith("(unused") and b.startswith("(unused"):
                continue
            risky.append((name((c, r)), name(o), a, b))

def pins_desc(ref):
    return ", ".join(f"{p}→{name(h)}" for p, h in P[ref]["pins"].items())

MD = []
A = MD.append
J = lambda pin: H("J2", pin)
GAP1, GAP2 = GAP_ROWS[0] + 1, GAP_ROWS[1] + 1
TOPROW = J3_ROW_A + 1

A(f"""# OpenTherm adapter on perfboard: build guide

Hand-built version of Ihor Melnyk's OpenTherm master adapter
(<http://ihormelnyk.com/opentherm_adapter>), plus a DS18B20 temperature sensor.
The ESP32 DevKit (30 pins) plugs on top. The pins match the ESPHome firmware as it is:
**GPIO22 = send, GPIO21 = receive, GPIO18 = DS18B20**, status LED on GPIO2 (on the ESP32 board itself).

Files:
- `layout/top.png`: where every part goes (component side)
- `layout/bottom.png`: the solder side, **mirrored** (what you see after flipping the board left to right)
- `docs/circuit.png`: easy-to-read circuit diagram
- `docs/schematic.pdf`: the same circuit in KiCad (electrical check clean)

**Holes are named like a chessboard: a letter for the column (A–{COLNAMES[COLS-1]}, left to right as seen from the top) and a number for the row (1–{ROWS}, top to bottom).**
Cut your 7 × 9 cm board down to **{ROWS} rows** (about 4 × 9 cm). Score a line along a row of holes with a craft knife and snap it.
On the bottom view the letters run backwards because the board is flipped.

![all parts](layout/parts.png)

![bottom view, mirrored](layout/bottom.png)

## 1. The one rule: two separate halves

The **boiler side** (rows 1–{GAP1-1}) and the **ESP32 side** (rows {GAP2+1}–{ROWS}) must never touch.
Only the two optocouplers U1/U2 bridge the pink gap (rows {GAP1}–{GAP2}), and nothing else may sit or be soldered in those two rows.
The boiler's minus (`VB-`) and the ESP32's `GND` are **never** connected.

## 2. Parts

You already have everything except the items marked **buy**.

| Qty | Part | Used as | Notes |
|---|---|---|---|
| 1 | Perfboard 7 × 9 cm, {COLS} × {ROWS} holes | | |
| 2 | Female header 1×15 | J2, J3 | |
| 2 | PC817 (no sockets — soldered flat) | U1, U2 | fits under ESP32 |
| 1 | 2N3906 PNP (TO-92) | Q1 | flat face toward you, legs down: E B C |
| 4 | 1N4148 | D1–D4 | |
| 1 | Zener 4.7 V | D5 | |
| 1 | Zener 15 V | D6 | |
| 1 | Zener 4.3 V | D7 | |
| 2 | 330 Ω | R1, R4 | orange-orange-brown |
| 1 | 220 Ω | R2 | red-red-brown |
| 1 | 100 Ω | R3 | brown-black-brown |
| 1 | 1.5 kΩ | R5 | brown-green-red |
| 1 | 1 kΩ | R6 | brown-black-red |
| 1 | 2.2 kΩ | R7 | red-red-red |
| 1 | 2.4 kΩ | R8 | red-yellow-red; DS18B20 pull-up |
| 1 | Green LED | LED1 | blinks when the ESP32 sends |
| 1 | Yellow LED | LED2 | blinks when the boiler answers |
| 1 | DS18B20 (TO-92), from the old shield | U3 | flat face toward you, legs down: GND DQ VDD |
| 1 | Screw terminal 2-pin 5.08 mm | J1 | boiler wires |
| — | Bare tinned wire ~0.5 mm (or cut component legs) | | bottom wiring |
| — | Insulated wire, about 30 cm | | {len(JUMPERS)} links on the bottom |

No fuse and no surge protector on this build: the boiler wires go straight from J1 to the D1–D4 bridge.
""")

A("## 3. Where every part goes\n")
A("Pin numbers follow the schematic. Check each part's direction **before** soldering.\n")
A("| Part | Value | Holes | Direction |\n|---|---|---|---|")
orient = {
    "D": lambda r: f"black band (cathode) at **{H(r,'1')}**",
    "Z": lambda r: f"black band (cathode) at **{H(r,'1')}**",
    "LED": lambda r: f"long leg (A) in **{H(r,'2')}**, short leg / flat edge in {H(r,'1')}",
    "DIP4": lambda r: f"dot (pin 1) at **{H(r,'1')}**",
    "R": lambda r: "either way",
    "TERM": lambda r: "wire openings face the right board edge",
    "TP": lambda r: "small loop of wire for the meter probe",
}
orient_to92 = {
    "Q1": lambda: f"E→{H('Q1','1')}, B→{H('Q1','2')}, C→{H('Q1','3')}; **flat face points up** (towards J3 / row 1); laid flat so it fits under the ESP32",
    "U3": lambda: f"GND→{H('U3','1')}, DQ→{H('U3','2')}, VDD→{H('U3','3')}; **flat face points up** (towards the board centre); outside the ESP32 outline",
}
order = ["R1","R2","R3","R4","R5","R6","R7","R8","D1","D2","D3","D4","D5","D6","D7",
         "U1","U2","Q1","U3","LED1","LED2","TP1","TP2","J1"]
for ref in order:
    d = P[ref]
    holes_txt = " ".join(name(h) for h in d["pins"].values())
    o = orient_to92[ref]() if d["kind"] == "TO92" else orient[d["kind"]](ref)
    A(f"| **{ref}** | {PARTS[ref][1]} | {holes_txt} | {o} |")
A(f"| **J2** | 1×15 female | row {J2_ROW+1}, {H('J2','15')}…{H('J2','1')} | ESP32 pins 3V3 ({J('15')}), GND ({J('14')}), D18 ({J('7')}), D21 ({J('5')}), D22 ({J('2')}) are wired; the rest only hold the board |")
A(f"| **J3** | 1×15 female | row {TOPROW}, {H('J3','15')}…{H('J3','1')} | mechanical only: holds the other side of the ESP32 |")
A("")

A("""## 4. Bottom wiring (solder side)

Every grey bar on the bottom view is one bare wire. Lay it flat on the pads and
solder it to **every** pad it crosses. Use the cut-off legs of the resistors and
diodes where they reach. The first runs go under where the ESP32 will sit; that's
fine, they are on the bottom of the board.
""")
A("| # | Net | Run (hole → hole) |\n|---|---|---|")
for i, (net, poly) in enumerate(W, 1):
    A(f"| {i} | {net} | {' → '.join(name(h) for h in poly)} |")
for net, a, b in JUMPERS:
    A(f"| insulated | {net} | **insulated wire on the bottom**, {name(a)} → {name(b)}, laid across the bare wires, soldered at both ends |")
A("")

A(f"""## 5. Soldering order

Do one step, check it, then go on. Low parts first, tall parts last.

1. **Resistors R1–R8.** Bend the legs to the hole spacing, push them in, bend the legs out a little underneath so they stay put, solder, and keep the cut-off legs for wiring.
2. **Diodes D1–D4 and zeners D5–D7.** Band = cathode. Check every band against the table **before** soldering.
3. **Q1** (laid flat so it fits under the ESP32) and the two test loops **VB+ / VB-**.
4. **Bottom wires** (table in section 4). Longest runs first, then the short links. The runs under the ESP32 must be flat — if a solder blob sticks up, press it down with the iron.
5. **Optocouplers U1/U2** (soldered directly, no sockets — there's not enough room under the ESP32). Dot = pin 1. The body fits in the gap.
6. **The two female headers.** Push both onto the ESP32's pins and set the ESP32 with its headers on the board: J2 in row {J2_ROW+1}, J3 in row {TOPROW}. Solder the two end pins of each header, pull the ESP32 off, then solder the rest.
7. **DS18B20 (U3)** (flat face up, away from the ESP32), then the **LEDs** (long leg = A), then screw terminal **J1** at the right edge.
8. **{len(JUMPERS)} insulated wires on the bottom, last**: {jumper_desc}. Lay each one across the bare wires and solder only its two ends; keep the iron away from the insulation.
9. Look at the whole bottom with a light behind it for solder bridges. Section 7 lists the tight spots.
""")

A("## 6. Meter checklist: should beep\n")
A("Meter on continuity (beep). **ESP32 not plugged in, boiler not connected.** "
  "Put one probe on the first hole and touch each of the others.\n")
for net, pins in sorted(nets().items(), key=lambda kv: (kv[0] not in BOILER_NETS, kv[0])):
    hs = sorted({f"{name(P[r]['pins'][p])} ({r}.{p})" for r, p in (x.split('.') for x in pins)})
    side = "boiler" if net in BOILER_NETS else "ESP32"
    A(f"- [ ] **{net}** ({side} side): " + " · ".join(hs))
A("")

A(f"""## 7. Meter checklist: must NOT beep

These pairs must be **silent**. A beep means a solder bridge or a wrong wire.

- [ ] **VB- (TP2, {H('TP2','1')}) ↔ ESP32 GND ({J('14')})**: the isolation. Most important.
- [ ] **VB+ (TP1, {H('TP1','1')}) ↔ VB- (TP2, {H('TP2','1')})**
- [ ] **3V3 ({J('15')}) ↔ GND ({J('14')})**
- [ ] **OT1 ({H('J1','1')}) ↔ OT2 ({H('J1','2')})**
- [ ] **NODE_B ({H('U1','4')}) ↔ NODE_U1E ({H('U1','3')})**: a bridge here holds the boiler line low
- [ ] **GPIO21 ({J('5')}) ↔ GPIO22 ({J('2')})**, **GPIO18 ({J('7')}) ↔ GND ({J('14')})**
- [ ] Any boiler-side hole (rows 1–{GAP1-1}) ↔ any ESP32-side hole (rows {GAP2+1}–{ROWS})

Spots where pads of **different** nets sit right next to each other (only a part's own neighbouring legs). Look at each one closely:
""")
A("| Hole | next to | Nets |\n|---|---|---|")
for a, b, n1, n2 in risky:
    A(f"| {a} | {b} | {n1} / {n2} |")
A("")

A(f"""## 8. Tests once built

Take them one at a time and don't skip ahead.

0. **Before connecting anything:** the "must NOT beep" checks in section 7, above all VB- ↔ GND and VB+ ↔ VB-.
1. **Boiler connected, ESP32 unplugged.** Meter on DC volts, black probe on **VB-** ({H('TP2','1')} loop), red on **VB+** ({H('TP1','1')} loop): expect **about 15–17 V**.
   - About **0 V**: no power from the boiler. Check J1 and the bridge diode directions.
   - About **3–5 V steady**: the line is held low (Q1 the wrong way round, U1 stuck on, or a bridge between {H('U1','3')} and {H('U1','4')}).
2. **ESP32 plugged in and running.** Still about 15–17 V, now flickering. Both LEDs blink about once a second (green = ESP32 sends, yellow = boiler answers). Then go back to the Home Assistant session: boiler readings should fill in, the **E83** error should clear, and the DS18B20 temperature should show a sensible room value.
   - Green blinks, yellow never does: the boiler isn't answering. Check U2's direction, R2/R3, D5.
   - Neither blinks: check that the ESP32 sits the right way round (USB to the left) and that ESPHome is running.
   - Temperature missing or −127 °C: check the DS18B20 direction and R8.

## What each part does

- **D1–D4**: bridge, so the two boiler wires can go either way round.
- **D6 (15 V) + R1 + Q1**: hold the line at its idle level of about 15–17 V.
- **U1 + D7 (4.3 V)**: when the ESP32 sends a bit (GPIO22 high, green LED on), U1 pulls Q1's base down and the line drops to about 5–7 V. That's how the boiler hears us.
- **R2/R3 + U2**: the boiler answers by drawing more current. That current lights U2's LED, U2 pulls GPIO21 high against R5, and the yellow LED shows it. **D5 (4.7 V)** protects this branch.
- **U3 + R8**: DS18B20 temperature sensor on GPIO18; R8 is the pull-up its data line needs.
""")

md = "\n".join(MD)
open(os.path.join(ROOT, "BUILD.md"), "w").write(md)

# ---------------- tiny markdown -> html
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"&lt;(https?://[^&]+)&gt;", r'<a href="\1">\1</a>', t)
    return t
out, lines, i = [], md.split("\n"), 0
while i < len(lines):
    l = lines[i]
    if l.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            rows.append([c.strip() for c in lines[i].strip("|").split("|")]); i += 1
        out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr>")
        for r in rows[2:]:
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
        out.append("</table>"); continue
    m = re.match(r"!\[(.*)\]\((.*)\)", l)
    if m:
        out.append(f'<p class="img"><img src="../{m.group(2)}" alt="{m.group(1)}"></p>')
    elif l.startswith("#"):
        n = len(l) - len(l.lstrip("#"))
        out.append(f"<h{n}>{inline(l[n:].strip())}</h{n}>")
    elif l.startswith("- [ ] "):
        out.append(f'<div class="chk">☐ {inline(l[6:])}</div>')
    elif l.startswith("- "):
        out.append(f"<ul><li>{inline(l[2:])}</li></ul>")
    elif re.match(r"^\s+- ", l):
        out.append(f'<ul class="sub"><li>{inline(l.strip()[2:])}</li></ul>')
    elif re.match(r"^\d+\. ", l):
        out.append(f"<p class='step'>{inline(l)}</p>")
    elif l.strip():
        para = [l]
        while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(\||#|!\[|- |\s+- |\d+\. )", lines[i + 1]):
            i += 1; para.append(lines[i])
        out.append(f"<p>{inline(' '.join(para))}</p>")
    i += 1
css = """body{font-family:Helvetica,Arial,sans-serif;font-size:11pt;max-width:900px;margin:24px auto;color:#111}
h1{font-size:20pt}h2{font-size:14pt;border-bottom:2px solid #333;margin-top:26px;page-break-after:avoid}
table{border-collapse:collapse;width:100%;font-size:9.5pt;margin:8px 0}td,th{border:1px solid #999;padding:3px 5px;vertical-align:top}
th{background:#eee}.img img{width:100%;page-break-inside:avoid}.img{page-break-before:always}
.chk{margin:3px 0 3px 8px;font-size:10.5pt}.step{margin:6px 0}ul{margin:2px 0}code{background:#f2f2f2;padding:0 3px}
ul.sub{margin-left:24px}"""
doc = f"<!doctype html><html><head><meta charset='utf-8'><title>OpenTherm adapter build guide</title><style>{css}</style></head><body>{''.join(out)}</body></html>"
hp = os.path.join(ROOT, "docs", "BUILD.html")
open(hp, "w").write(doc)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={os.path.abspath(os.path.join(ROOT, 'docs', 'BUILD.pdf'))}",
                "file://" + os.path.abspath(hp)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("wrote BUILD.md, docs/BUILD.html, docs/BUILD.pdf;", len(risky), "adjacent-pad spots")
