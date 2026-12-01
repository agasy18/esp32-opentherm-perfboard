"""Perfboard layout - HALF board: 24 columns x 15 rows (cut from the 7 x 9 cm board).

Coordinates are (col, row), both 0-based, seen from the TOP (component side).
Columns are labelled A..X left to right, rows 1..16 top to bottom.
The ESP32 sits with USB to the LEFT and its antenna to the RIGHT. Its pin row
D23 ... 3V3 goes into header J2 (row 11); the other row into J3 (row 1).

The boiler circuit sits UNDER the ESP32 (rows 3-8), between the two headers.
The ESP32-side parts (resistors, LEDs, temperature sensor) sit below J2
(rows 12-15), outside the ESP32, where you can see them.
The two optocouplers stand across the empty gap (rows 9-10).

Bottom wiring is bare tinned wire (or bent component legs) soldered along
the pads; it comes from layout_wires.py (made by autoroute.py).
JUMPERS are insulated wires on the top side.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from netlist import PARTS, ESP_RIGHT, ESP_LEFT, BOILER_NETS, ESP_NETS

COLS, ROWS = 24, 15
COLNAMES = "ABCDEFGHIJKLMNOPQRSTUVWX"

def name(h):
    c, r = h
    return f"{COLNAMES[c]}{r + 1}"

J3_ROW_A = 0                # header for the ESP32's left pin row (only holds it)
J2_ROW = 10                 # signal header (ESP32 right pin row); 9 empty rows between
J3_ROW_B = None
GAP_ROWS = (8, 9)           # isolation gap, must stay empty
BOILER_ROWS = range(2, 8)   # rows 3-8: boiler circuit, under the ESP32
ESP_ROWS = range(10, 15)    # rows 11-15: ESP32-side parts
HDR_COL = lambda pin: 19 - pin   # header pin 1 (D23 / EN, antenna end) at column 18 ... pin 15 at column 4

def zone(net, h):
    rows = BOILER_ROWS if net in BOILER_NETS else ESP_ROWS
    return h[1] in rows

# ---------------------------------------------------------------- parts
# pins: {pin_number: (col, row)}; draw: hints for the renderer
P = {}
def part(ref, pins, **draw):
    P[ref] = dict(pins=pins, **draw)

part("J2", {str(k): (HDR_COL(k), J2_ROW) for k in range(1, 16)}, kind="header")
part("J3", {str(k): (HDR_COL(k), J3_ROW_A) for k in range(1, 16)}, kind="header")

# optocouplers straddle the gap: boiler pins on row 8, ESP32 pins on row 11
part("U2", {"2": (1, 7), "1": (2, 7), "3": (1, 10), "4": (2, 10)}, kind="DIP4")
part("U1", {"4": (20, 7), "3": (21, 7), "1": (20, 10), "2": (21, 10)}, kind="DIP4")

# PLACED (SA aesp_34 + aboiler_36, routed by autoroute)
part("LED1", {'1': (22, 13), '2': (21, 13)}, kind="LED", color="#2db84d")
part("LED2", {'1': (8, 12), '2': (9, 12)}, kind="LED", color="#f2c200")
part("R4", {'1': (16, 12), '2': (20, 12)}, kind="R")
part("R5", {'1': (1, 11), '2': (5, 11)}, kind="R")
part("R6", {'1': (17, 14), '2': (21, 14)}, kind="R")
part("R7", {'1': (14, 12), '2': (10, 12)}, kind="R")
part("R8", {'1': (4, 13), '2': (0, 13)}, kind="R")
part("U3", {'3': (3, 12), '2': (4, 12), '1': (5, 12)}, kind="TO92", flat="up")
part("D1", {'1': (18, 4), '2': (22, 4)}, kind="D", lab="inside")
part("D2", {'1': (16, 3), '2': (20, 3)}, kind="D", lab="inside")
part("D3", {'1': (22, 5), '2': (19, 5)}, kind="D", lab="inside")
part("D4", {'1': (21, 2), '2': (18, 2)}, kind="D", lab="inside")
part("D5", {'1': (9, 4), '2': (5, 4)}, kind="Z")
part("D6", {'1': (7, 2), '2': (4, 2)}, kind="Z")
part("D7", {'1': (21, 6), '2': (17, 6)}, kind="Z")
part("J1", {'2': (23, 3), '1': (23, 5)}, kind="TERM")
part("Q1", {'3': (11, 4), '2': (12, 4), '1': (13, 4)}, kind="TO92", flat="up")
part("R1", {'1': (14, 2), '2': (10, 2)}, kind="R")
part("R2", {'1': (7, 5), '2': (3, 5)}, kind="R")
part("R3", {'1': (2, 6), '2': (2, 2)}, kind="R")
part("TP1", {'1': (16, 4)}, kind="TP")
part("TP2", {'1': (0, 4)}, kind="TP")

# ---------------------------------------------------------------- wires
try:
    from layout_wires import W, JUMPERS
except ImportError:
    W, JUMPERS = [], []
# how each top jumper is drawn: straight
JUMPERS_DRAW = [(n, a, b, []) for n, a, b in JUMPERS]

# ---------------------------------------------------------------- helpers
def expand(poly):
    out = [poly[0]]
    for (c0, r0), (c1, r1) in zip(poly, poly[1:]):
        assert c0 == c1 or r0 == r1, f"diagonal run {poly}"
        dc = (c1 > c0) - (c1 < c0); dr = (r1 > r0) - (r1 < r0)
        c, r = c0, r0
        while (c, r) != (c1, r1):
            c += dc; r += dr
            out.append((c, r))
    return out

def pin_nets():
    """hole -> (ref, pin, net or None)"""
    holes = {}
    for ref, d in P.items():
        pinmap = PARTS[ref][2]
        for pin, h in d["pins"].items():
            assert h not in holes, f"hole {name(h)} used twice ({ref}.{pin} and {holes[h][0]})"
            holes[h] = (ref, pin, pinmap.get(pin))
    return holes
