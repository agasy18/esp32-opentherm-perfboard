"""Generate kicad/opentherm-carrier.kicad_sch from netlist.py.

Every pin gets a short wire stub ending in a net label, so the connections
are exactly the netlist. Unused header pins get no-connect flags.
"""
import copy, math, os, sys, uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, dump, find, Sym
from netlist import PARTS, ESP_RIGHT, ESP_LEFT

LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"
OUT = os.path.join(os.path.dirname(__file__), "..", "kicad", "opentherm-carrier.kicad_sch")
PROJECT = "opentherm-carrier"
ROOT = str(uuid.uuid5(uuid.NAMESPACE_DNS, "opentherm-carrier-root"))
_n = [0]
def U():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"otc-{_n[0]}"))

S = Sym
def font(size=1.27, hide=False, justify=None):
    e = [S("effects"), [S("font"), [S("size"), size, size]]]
    if justify:
        e.append([S("justify")] + [S(j) for j in justify.split()])
    if hide:
        e.append([S("hide"), S("yes")])
    return e

_libcache = {}
def lib_symbol(lib, name):
    if lib not in _libcache:
        _libcache[lib] = parse(open(LIB + lib + ".kicad_sym").read())[0]
    root = _libcache[lib]
    syms = {s[1]: s for s in find(root, "symbol")}
    s = syms[name]
    ext = find(s, "extends")
    if ext:
        base = copy.deepcopy(syms[ext[0][1]])
        props = [c for c in s if isinstance(c, list) and c[0] == S("property")]
        body = [c for c in base if not (isinstance(c, list) and c[0] in (S("property"), S("extends")))]
        for c in body:
            if isinstance(c, list) and c[0] == S("symbol"):
                c[1] = c[1].replace(ext[0][1], name, 1)
        s = body[:2] + props + body[2:]
        s[1] = name
    else:
        s = copy.deepcopy(s)
    pins = {}
    for sub in find(s, "symbol"):
        for p in find(sub, "pin"):
            at = find(p, "at")[0]
            pins[find(p, "number")[0][1]] = (float(at[1]), float(at[2]), float(at[3]))
    s[1] = f"{lib}:{name}"
    return s, pins

def xform(px, py, rot):
    x, y = px, -py                      # library is y-up, schematic y-down
    for _ in range(int(rot // 90)):     # each 90 deg: (x, y) -> (y, -x)
        x, y = y, -x
    return x, y

g = lambda v: round(v / 1.27) * 1.27    # snap to the 50 mil grid

# ---------- placement (mm, A4 landscape) ----------
PLACE = {
    # boiler side, left part of the sheet
    "J1": (25.4, 50.8, 0),
    "D1": (83.82, 38.1, 0),   "D2": (83.82, 55.88, 0), "D3": (83.82, 73.66, 0), "D4": (83.82, 91.44, 0),
    "TP1": (25.4, 81.28, 0),  "TP2": (25.4, 101.6, 0),
    "Q1": (114.3, 40.64, 0),  "R1": (114.3, 68.58, 0), "D6": (114.3, 93.98, 90),
    "D5": (139.7, 40.64, 90), "R2": (139.7, 68.58, 0), "R3": (139.7, 93.98, 0),
    "D7": (114.3, 121.92, 90),
    # optocouplers in the middle
    "U1": (165.1, 132.08, 0), "U2": (165.1, 160.02, 0),
    # ESP32 side, right part of the sheet
    "R4": (208.28, 40.64, 90), "R6": (208.28, 63.5, 90), "LED1": (208.28, 86.36, 180),
    "R5": (208.28, 109.22, 0), "R7": (208.28, 137.16, 90), "LED2": (208.28, 160.02, 180),
    "J2": (264.16, 60.96, 0),  "J3": (264.16, 137.16, 0),
    "U3": (233.68, 160.02, 0), "R8": (233.68, 132.08, 0),
}

lib_syms, pin_tables = {}, {}
for ref, ((lib, name), _, _) in PARTS.items():
    key = f"{lib}:{name}"
    if key not in lib_syms:
        lib_syms[key], pin_tables[key] = lib_symbol(lib, name)

items = []
for ref, ((lib, name), value, pinmap) in PARTS.items():
    key = f"{lib}:{name}"
    x, y, rot = PLACE[ref]
    pins = pin_tables[key]
    fp = ""
    fa = 90 if rot % 180 == 90 else 0          # keep field text horizontal on screen
    fx, fy = 3.81, -6.35
    if name == "PC817":
        fx, fy = -5.08, -9.5
    elif name == "DS18B20":
        fx, fy = 5.08, -2.54
    elif rot % 180 == 90:
        fx, fy = -3.81, -5.6
    sym = [S("symbol"), [S("lib_id"), key], [S("at"), x, y, rot], [S("unit"), 1],
           [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
           [S("dnp"), S("no")], [S("uuid"), U()],
           [S("property"), "Reference", ref, [S("at"), x + fx, y + fy, fa], font(justify="left")],
           [S("property"), "Value", value, [S("at"), x + fx, y + fy + 2.35, fa], font(justify="left")],
           [S("property"), "Footprint", fp, [S("at"), x, y, 0], font(hide=True)],
           [S("property"), "Datasheet", "", [S("at"), x, y, 0], font(hide=True)]]
    for num in pins:
        sym.append([S("pin"), num, [S("uuid"), U()]])
    sym.append([S("instances"), [S("project"), PROJECT,
                [S("path"), "/" + ROOT, [S("reference"), ref], [S("unit"), 1]]]])
    items.append(sym)

    for num, (px, py, pang) in pins.items():
        dx, dy = xform(px, py, rot)
        ex, ey = g(x + dx), g(y + dy)
        # outward direction = opposite of the pin's direction into the body
        bx, by = math.cos(math.radians(pang)), math.sin(math.radians(pang))
        ox, oy = xform(-bx, -by, rot)
        ox, oy = round(ox), round(oy)
        net = pinmap.get(num)
        if net is None:
            items.append([S("no_connect"), [S("at"), ex, ey], [S("uuid"), U()]])
            # label the header pin with the ESP32 pin name for readability
            if ref in ("J2", "J3"):
                nm = (ESP_RIGHT if ref == "J2" else ESP_LEFT)[int(num) - 1]
                items.append([S("text"), nm, [S("exclude_from_sim"), S("no")],
                              [S("at"), ex - 2.54, ey, 0], font(1.0, justify="right"), [S("uuid"), U()]])
            continue
        stub = 2.54
        lx, ly = g(ex + ox * stub), g(ey + oy * stub)
        items.append([S("wire"), [S("pts"), [S("xy"), ex, ey], [S("xy"), lx, ly]],
                      [S("stroke"), [S("width"), 0], [S("type"), S("default")]], [S("uuid"), U()]])
        ang, just = {(1, 0): (0, "left bottom"), (-1, 0): (180, "right bottom"),
                     (0, -1): (90, "left bottom"), (0, 1): (270, "right bottom")}[(ox, oy)]
        text = net
        if ref in ("J2",):
            text = net  # pin name shown via label already (GPIO22 etc.)
        items.append([S("label"), text, [S("at"), lx, ly, ang], font(justify=just), [S("uuid"), U()]])

# PWR_FLAGs: GND and 3V3 come from the ESP32 through the header (passive pins)
flag_key = "power:PWR_FLAG"
lib_syms[flag_key], _fp = lib_symbol("power", "PWR_FLAG")
for i, (net, x, y) in enumerate((("GND", 241.3, 30.48), ("3V3", 254.0, 30.48)), 1):
    ref = f"#FLG0{i}"
    items.append([S("symbol"), [S("lib_id"), flag_key], [S("at"), x, y, 0], [S("unit"), 1],
                  [S("exclude_from_sim"), S("no")], [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
                  [S("dnp"), S("no")], [S("uuid"), U()],
                  [S("property"), "Reference", ref, [S("at"), x, y - 5, 0], font(hide=True)],
                  [S("property"), "Value", "PWR_FLAG", [S("at"), x, y - 3.8, 0], font(1.0)],
                  [S("property"), "Footprint", "", [S("at"), x, y, 0], font(hide=True)],
                  [S("property"), "Datasheet", "", [S("at"), x, y, 0], font(hide=True)],
                  [S("pin"), "1", [S("uuid"), U()]],
                  [S("instances"), [S("project"), PROJECT,
                   [S("path"), "/" + ROOT, [S("reference"), ref], [S("unit"), 1]]]]])
    items.append([S("wire"), [S("pts"), [S("xy"), x, y], [S("xy"), x, y + 2.54]],
                  [S("stroke"), [S("width"), 0], [S("type"), S("default")]], [S("uuid"), U()]])
    items.append([S("label"), net, [S("at"), x, y + 2.54, 270], font(justify="right bottom"), [S("uuid"), U()]])

def note(txt, x, y, size=2.0):
    items.append([S("text"), txt, [S("exclude_from_sim"), S("no")], [S("at"), x, y, 0],
                  font(size, justify="left"), [S("uuid"), U()]])

note("BOILER SIDE (isolated) - never connect VB- to ESP32 GND", 12.7, 20.32, 2.5)
note("ESP32 SIDE", 190.5, 20.32, 2.5)
note("U1 / U2 straddle the isolation gap", 147.32, 116.84, 1.8)
note("Q1: 2N3906 drawn with the generic PNP E-B-C symbol. U3 DS18B20 on GPIO18 with R8 4.7k pull-up (addition).", 12.7, 187.96, 1.8)
note("J2 pin 1 = D23 (antenna end). Only D22, D21, D18, GND, 3V3 are used. ESP32 5V/VIN is NOT connected.", 12.7, 193.04, 1.8)

sch = [S("kicad_sch"), [S("version"), 20250114], [S("generator"), "eeschema"],
       [S("generator_version"), "9.0"], [S("uuid"), ROOT], [S("paper"), "A4"],
       [S("title_block"), [S("title"), "OpenTherm master adapter - perfboard carrier for ESP32 DevKit"],
        [S("date"), "2026-11-30"], [S("rev"), "2"],
        [S("comment"), 1, "Circuit: Ihor Melnyk, ihormelnyk.com/opentherm_adapter (master side)"],
        [S("comment"), 2, "GPIO22 = OT out, GPIO21 = OT in (matches ESPHome boiler-ot.yaml)"]],
       [S("lib_symbols")] + list(lib_syms.values())]
sch += items
sch += [[S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]],
        [S("embedded_fonts"), S("no")]]

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(dump(sch) + "\n")
pro = os.path.join(os.path.dirname(OUT), PROJECT + ".kicad_pro")
if not os.path.exists(pro):
    open(pro, "w").write('{"meta": {"filename": "%s.kicad_pro", "version": 3}}\n' % PROJECT)
print("wrote", os.path.abspath(OUT))
