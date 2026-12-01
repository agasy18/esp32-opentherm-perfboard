"""The one complete PDF: docs/OpenTherm-adapter.pdf
circuit, layout drawings, parts, wiring list, soldering order, meter checks, tests, ESPHome, photos.
Run render_layout.py, draw_circuit.py and gen_build.py first (the build steps come from BUILD.md).
"""
import html, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from layout import P, JUMPERS, name, ROWS, COLS, GAP_ROWS
from netlist import PARTS
from mdhtml import md_to_html, sections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
S = sections(open(os.path.join(ROOT, "BUILD.md")).read())
def renum(t):
    return (t.replace("(table in section 4)", "(section 7)").replace("Section 7 lists", "Section 10 lists")
             .replace("checks in section 7", "checks in section 10"))
def sec(key, anchor, num):
    title, body = S[key]
    title = title.split(". ", 1)[-1]
    return f'<section id="{anchor}"><h2>{num}. {html.escape(title)}</h2>{md_to_html(renum(body))}</section>'
WR = [l.strip("|").split("|") for l in S["4"][1].splitlines() if l.startswith("|")][2:]
WR = [[c.strip().replace("**insulated wire on the bottom**, ", "").replace(", laid across the bare wires, soldered at both ends", "") for c in r] for r in WR]
def wire_tbl(rows):
    return ("<table><tr><th>#</th><th>Net</th><th>Run (hole → hole)</th></tr>" +
            "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td class='holes'>{html.escape(c)}</td></tr>" for a, b, c in rows) + "</table>")
H = lambda ref, pin: name(P[ref]["pins"][pin])
img = lambda rel: "file://" + os.path.join(ROOT, rel)

BANDS = {"330": "orange orange brown", "220": "red red brown", "100": "brown black brown",
         "1.5k": "brown green red", "1k": "brown black red", "2.2k": "red red red", "2.4k": "red yellow red", "4.7k": "yellow violet red"}

def where(ref):
    return " – ".join(name(h) for h in P[ref]["pins"].values())

def direction(ref):
    k = P[ref]["kind"]
    if k == "R":
        return "either way"
    if k in ("D", "Z"):
        return f"black band at <b>{H(ref, '1')}</b>"
    if k == "LED":
        return f"long leg at <b>{H(ref, '2')}</b>"
    if k == "DIP4":
        return f"dot (pin 1) at <b>{H(ref, '1')}</b>"
    if ref == "Q1":
        return (f"E {H('Q1','1')}, B {H('Q1','2')}, C {H('Q1','3')}. "
                "Push it down low (under 8 mm) so the ESP32 fits over it")
    if ref == "U3":
        return f"GND {H('U3','1')}, DQ {H('U3','2')}, VDD {H('U3','3')}"
    if k == "TERM":
        return "openings face the right edge"
    return "–"

# ref, what it is, what it does
INFO = [
    ("J1", "screw terminal, 2 pins", "the two OpenTherm wires from the boiler go here, either way round"),
    ("D1", "diode 1N4148", "bridge (with D2–D4): the boiler wires can go either way round"),
    ("D2", "diode 1N4148", "bridge"),
    ("D3", "diode 1N4148", "bridge"),
    ("D4", "diode 1N4148", "bridge"),
    ("Q1", "PNP transistor 2N3906", "holds the boiler line at its idle level (about 15–17 V)"),
    ("R1", "resistor 330 Ω", "feeds Q1's base"),
    ("D6", "zener 15 V", "sets the idle line level with Q1"),
    ("D7", "zener 4.3 V", "sets the low level when the ESP32 sends a bit"),
    ("D5", "zener 4.7 V", "protects the receive branch"),
    ("R2", "resistor 220 Ω", "the boiler's reply current flows through R2/R3 and lights U2"),
    ("R3", "resistor 100 Ω", "with R2: reply current sense"),
    ("TP1", "test point VB+", "meter red probe: line voltage"),
    ("TP2", "test point VB-", "meter black probe: boiler minus"),
    ("U1", "optocoupler PC817 (send)", "ESP32 → boiler: pulls the line low to send"),
    ("U2", "optocoupler PC817 (receive)", "boiler → ESP32: turns on when the boiler answers"),
    ("R4", "resistor 330 Ω", "limits the current into U1's LED from GPIO22"),
    ("R5", "resistor 1.5 kΩ", "holds GPIO21 low when nothing is received"),
    ("R6", "resistor 1 kΩ", "green LED resistor"),
    ("R7", "resistor 2.2 kΩ", "yellow LED resistor"),
    ("LED1", "green LED", "blinks when the ESP32 sends"),
    ("LED2", "yellow LED", "blinks when the boiler answers"),
    ("U3", "DS18B20 temperature sensor", "room temperature on GPIO18"),
    ("R8", "resistor 2.4 kΩ", "pull-up the DS18B20 data line needs"),
]

rows = []
for ref, what, does in INFO:
    val = PARTS[ref][1]
    band = BANDS.get(val, "")
    rows.append(f"<tr><td class='ref'>{ref}</td><td>{what}{'<br><span class=band>' + band + '</span>' if band else ''}</td>"
                f"<td>{does}</td><td class='holes'>{where(ref)}</td><td>{direction(ref)}</td></tr>")
rows.append(f"<tr><td class='ref'>J2</td><td>female header 1×15</td><td>ESP32 pin row with D22, D21, D18, GND, 3V3</td>"
            f"<td class='holes'>row 11, {H('J2','15')}–{H('J2','1')}</td><td>–</td></tr>")
rows.append(f"<tr><td class='ref'>J3</td><td>female header 1×15</td><td>holds the other ESP32 pin row (not wired)</td>"
            f"<td class='holes'>row 1, {H('J3','15')}–{H('J3','1')}</td><td>–</td></tr>")

ESPHOME = """opentherm:
  in_pin: GPIO21      # receive
  out_pin: GPIO22     # send
  sync_mode: true

one_wire:
  - platform: gpio
    pin: GPIO18       # DS18B20

status_led:
  pin: GPIO2

switch:
  - platform: opentherm
    ch_enable:  {name: "Heating"}
    dhw_enable: {name: "Hot water"}

number:
  - platform: opentherm
    t_set:     {name: "Heating water setpoint", min_value: 20, max_value: 75}
    t_dhw_set: {name: "Hot water setpoint", min_value: 35, max_value: 60}

sensor:
  - platform: opentherm
    t_boiler:      {name: "Boiler water temperature"}
    t_ret:         {name: "Return water temperature"}
    rel_mod_level: {name: "Flame modulation"}
    ch_pressure:   {name: "Water pressure"}
  - platform: dallas_temp
    name: "Room temperature"

binary_sensor:
  - platform: opentherm
    flame_on:         {name: "Flame"}
    fault_indication: {name: "Boiler fault"}"""

gap = f"{GAP_ROWS[0]+1}–{GAP_ROWS[1]+1}"

doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>OpenTherm adapter</title><style>
@page {{ size: A4 landscape; margin: 10mm; }}
body {{ font-family: Helvetica, Arial, sans-serif; color:#111; margin:0; font-size:11pt; }}
section {{ page-break-after: always; }}
section:last-child {{ page-break-after: auto; }}
h1 {{ font-size: 26pt; margin: 0 0 6px; }}
h2 {{ font-size: 16pt; margin: 0 0 6px; border-bottom: 3px solid #111; padding-bottom: 3px; }}
.fig {{ width: 100%; max-height: 170mm; object-fit: contain; display:block; margin: 0 auto; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.3pt; line-height: 1.15; }}
th, td {{ border: 1px solid #888; padding: 2px 5px; vertical-align: top; }}
th {{ background: #111; color: #fff; text-align: left; }}
tr:nth-child(even) td {{ background: #f3f3f3; }}
td.ref {{ font-weight: bold; white-space: nowrap; }}
td.holes {{ font-family: Menlo, monospace; white-space: nowrap; }}
.band {{ color: #555; font-size: 8pt; }}
.toc a {{ color: #0b57d0; text-decoration: none; font-size: 15pt; line-height: 1.9; }}
.box {{ border: 3px solid #c00; padding: 8px 12px; margin: 12px 0; font-size: 12pt; }}
ul {{ margin: 4px 0; }} li {{ margin: 3px 0; }}
.chk {{ margin: 3px 0 3px 8px; font-size: 10.5pt; }} .step {{ margin: 6px 0; }} ul.sub {{ margin-left: 24px; }}
h3 {{ font-size: 13pt; margin: 14px 0 4px; }}
.two {{ display: flex; gap: 24px; }} .two > div {{ flex: 1; }}
pre.code {{ background:#f4f4f4; border:1px solid #ccc; padding:8px 10px; font-size:8.5pt; line-height:1.3; white-space:pre; }}
code {{ font-family: Menlo, monospace; font-size: 9.5pt; }}
</style></head><body>

<section>
<h1>OpenTherm adapter for ESP32</h1>
<p style="font-size:13pt">Hand-built on perfboard (Ihor Melnyk's design) (tested on a Baxi boiler), with a DS18B20 room sensor.
GPIO22 = send, GPIO21 = receive, GPIO18 = temperature.</p>
<div class="two"><div>
<div class="toc">
<a href="#circuit">1. Circuit diagram</a><br>
<a href="#placement">2. Placement: where every part goes</a><br>
<a href="#board">3. Whole board: parts and wires</a><br>
<a href="#bottom">4. Bottom side, for soldering</a><br>
<a href="#buy">5. Parts list</a><br>
<a href="#parts">6. Every part: what, where, which way</a><br>
<a href="#wires">7. Bottom wiring list</a><br>
<a href="#order">8. Soldering order</a><br>
<a href="#beep">9. Meter check: should beep</a><br>
<a href="#silent">10. Meter check: must NOT beep</a><br>
<a href="#tests">11. Tests once built</a><br>
<a href="#esphome">12. ESPHome and troubleshooting</a><br>
<a href="#photos">13. Photos of the finished board</a>
</div></div><div>
<img src="{img('photos/board-with-esp32.jpg')}" style="width:100%; border-radius:6px">
</div></div>
<div class="box"><b>The one rule:</b> the boiler half (rows 1–8) and the ESP32 half (rows 11–{ROWS}) never touch.
Nothing goes in rows {gap}, except the two optocouplers U1 and U2. Boiler minus (VB-) and ESP32 GND are never connected.</div>
<p>Board: {COLS} × {ROWS} holes, cut from the 7 × 9 cm board. Holes are named like chess squares: letter = column, number = row,
as seen from the top.</p>
</section>

<section id="circuit">
<h2>1. Circuit diagram</h2>
<img class="fig" src="{img('docs/circuit.png')}">
</section>

<section id="placement">
<h2>2. Placement: where every part goes</h2>
<img class="fig" src="{img('layout/placement.png')}">
</section>

<section id="board">
<h2>3. Whole board, seen from the top</h2>
<img class="fig" src="{img('layout/joint.png')}">
</section>

<section id="bottom">
<h2>4. Bottom side (board flipped left to right): this is what you solder</h2>
<img class="fig" src="{img('layout/bottom.png')}">
</section>

{sec("2", "buy", 5)}

<section id="parts">
<h2>6. Every part: what, where, which way</h2>
<table><tr><th>Ref</th><th>Part</th><th>What it does</th><th>Holes</th><th>Which way</th></tr>
{''.join(rows)}
</table>
</section>

<section id="wires">
<h2>7. Bottom wiring list</h2>
<p><b>Bare wires</b> (coloured on the bottom view): lay flat on the pads and solder at every pad a part leg comes through.
Cut-off resistor and diode legs work well. <b>The {len(JUMPERS)} insulated wires go on last</b>: lay each one across the bare wires and
solder only its two ends. Keep the bottom flat under the ESP32.</p>
<div class="two"><div>{wire_tbl(WR[:21])}</div><div>{wire_tbl(WR[21:])}</div></div>
</section>

{sec("5", "order", 8)}
{sec("6", "beep", 9)}
{sec("7", "silent", 10)}

<section id="tests">
<h2>11. Tests once built</h2>
{md_to_html(renum(S["8"][1]))}
<h3>What each part does</h3>
{md_to_html(S["What each part does"][1])}
</section>

<section id="esphome">
<h2>12. ESPHome and troubleshooting</h2>
<div class="two"><div>
<p>Full example: <code>esphome/boiler-ot.yaml</code> in the repository. The important part:</p>
<pre class="code">{html.escape(ESPHOME)}</pre>
</div><div>
<p><b>The ESP32 doesn't start after a power cut</b> (only the red LED is on), but starts when you press EN
or open the serial monitor: the USB power supply is too weak or rises too slowly. Use a good 5 V, 1 A or
better charger with a short cable. A 10 µF capacitor between EN and GND also helps.</p>
<p><b>The yellow LED never blinks:</b> the boiler is not answering. Check 15–17 V between VB+ and VB-,
the direction of U2 and the zeners, and that R2 and R3 are in place.</p>
<p><b>Random invalid-response errors:</b> keep <code>sync_mode: true</code>.</p>
<p><b>The boiler ignores commands:</b> only one OpenTherm master can be on the line. Remove any other thermostat from the two wires.</p>
<p>Which values a boiler reports differs by model. Values it doesn't support simply don't appear.</p>
</div></div>
</section>

<section id="photos">
<h2>13. Photos of the finished board</h2>
<div class="two">
<div><img src="{img('photos/board-top.jpg')}" style="width:100%; max-height:165mm; object-fit:contain"><p style="text-align:center">Top, without the ESP32</p></div>
<div><img src="{img('photos/board-bottom.jpg')}" style="width:100%; max-height:165mm; object-fit:contain"><p style="text-align:center">Bottom: bare wires and solder</p></div>
</div>
</section>
</body></html>"""

hp = os.path.join(ROOT, "docs", "OpenTherm-adapter.html")
pdf = os.path.join(ROOT, "docs", "OpenTherm-adapter.pdf")
open(hp, "w").write(doc)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={pdf}", "file://" + hp], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("wrote", pdf)
