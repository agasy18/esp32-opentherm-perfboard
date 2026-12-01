"""Render the perfboard layout to SVG + PNG.

layout/top.svg     component side, as you look at it while placing parts
layout/bottom.svg  solder side, MIRRORED (flip the board left-right to see this)
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from layout import P, W, JUMPERS, JUMPERS_DRAW, expand, COLS, ROWS, COLNAMES, J2_ROW, J3_ROW_A, J3_ROW_B, GAP_ROWS, HDR_COL, pin_nets
from netlist import PARTS, ESP_RIGHT, ESP_LEFT, BOILER_NETS

OUT = os.path.join(os.path.dirname(__file__), "..", "layout")
S = 30          # px per 2.54 mm
M = 60          # margin
NETCOL = {"GND": "#222", "3V3": "#d62728", "GPIO21": "#1f77b4", "GPIO22": "#9467bd",
          "VB+": "#e4572e", "VB-": "#3b3b98"}

def svg_doc(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
            f'<text x="{w/2}" y="28" font-size="20" font-weight="bold" text-anchor="middle">{title}</text>\n'
            + body + "\n</svg>\n")

class View:
    def __init__(self, mirrored):
        self.m = mirrored
    def x(self, c):
        c = (COLS - 1 - c) if self.m else c
        return M + S / 2 + c * S
    def y(self, r):
        return M + 20 + S / 2 + r * S
    def xy(self, h):
        return self.x(h[0]), self.y(h[1])

def board(v, out):
    W_, H_ = COLS * S, ROWS * S
    x0, y0 = M, M + 20
    out.append(f'<rect x="{x0}" y="{y0}" width="{W_}" height="{H_}" rx="8" fill="#e7d9a8" stroke="#8a7a45" stroke-width="2"/>')
    # isolation gap band
    gy0 = v.y(GAP_ROWS[0]) - S / 2
    out.append(f'<rect x="{x0}" y="{gy0}" width="{W_}" height="{2*S}" fill="#ffd6d6" opacity="0.8"/>')
    out.append(f'<text x="{v.x(11)}" y="{gy0 + S + 6}" font-size="15" fill="#b00000" text-anchor="middle" '
               f'font-weight="bold">ISOLATION GAP: keep empty</text>')
    for c in range(COLS):
        for r in range(ROWS):
            out.append(f'<circle cx="{v.x(c)}" cy="{v.y(r)}" r="5.2" fill="#c98a3a"/>'
                       f'<circle cx="{v.x(c)}" cy="{v.y(r)}" r="2.2" fill="#fff"/>')
    for c in range(COLS):
        for yy in (y0 - 8, y0 + H_ + 18):
            out.append(f'<text x="{v.x(c)}" y="{yy}" font-size="13" text-anchor="middle" fill="#555">{COLNAMES[c]}</text>')
    for r in range(ROWS):
        for xx, anc in ((x0 - 8, "end"), (x0 + W_ + 8, "start")):
            out.append(f'<text x="{xx}" y="{v.y(r)+4}" font-size="12" text-anchor="{anc}" fill="#555">{r+1}</text>')
    # side labels inside the gap band, right end
    gx = x0 + W_ - 10 if not v.m else x0 + 10
    anc = "end" if not v.m else "start"
    out.append(f'<text x="{gx}" y="{gy0 + 0.75*S}" font-size="13" fill="#a03010" font-weight="bold" text-anchor="{anc}">BOILER SIDE above</text>')
    out.append(f'<text x="{gx}" y="{gy0 + 1.7*S}" font-size="13" fill="#1f5fa0" font-weight="bold" text-anchor="{anc}">ESP32 SIDE below</text>')

def wires(v, out, bold):
    for net, poly in W:
        pts = " ".join(f"{v.x(c)},{v.y(r)}" for c, r in poly)
        if bold:
            out.append(f'<polyline points="{pts}" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
            out.append(f'<polyline points="{pts}" fill="none" stroke="{NETCOLOR[net]}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            out.append(f'<polyline points="{pts}" fill="none" stroke="#555" stroke-width="3" stroke-dasharray="6 4" '
                       f'stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/>')
    if bold:  # filled = a part leg is soldered here; ring = the wire only passes over the hole
        pins = pin_nets()
        for net, poly in W:
            for h in expand(poly):
                if h in pins:
                    out.append(f'<circle cx="{v.x(h[0])}" cy="{v.y(h[1])}" r="6" fill="{NETCOLOR[net]}" stroke="#fff" stroke-width="1.5"/>')
                else:
                    out.append(f'<circle cx="{v.x(h[0])}" cy="{v.y(h[1])}" r="4.5" fill="#fff" stroke="#333" stroke-width="1.8"/>')

def _jpts(v):
    from jumper_route import routes
    R = routes()
    return [(net, [(v.x(c), v.y(r)) for c, r in R[i]]) for i, (net, a, b) in enumerate(JUMPERS)]

def jumper_lines(v, out):
    """the insulated wires themselves; drawn BEFORE the bare tracks so the tracks stay visible where they cross"""
    for net, pts in _jpts(v):
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        out.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" opacity="0.8"/>')
        out.append(f'<path d="{d}" fill="none" stroke="#000" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>')

def jumper_marks(v, out):
    """end dots and name tags, drawn on top"""
    for net, pts in _jpts(v):
        segs = list(zip(pts, pts[1:]))
        (x0, y0), (x1, y1) = max(segs, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        tw = 9 * len(net) + 26
        tw = 7 * len(net) + 14
        out.append(f'<rect x="{mx-tw/2}" y="{my-8}" width="{tw}" height="16" rx="8" fill="#fff" stroke="#000" stroke-width="1"/>')
        label(out, mx, my + 4, net, 10)
        for (x, y) in (pts[0], pts[-1]):
            out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#000" stroke="#fff" stroke-width="1.5"/>')

def jumpers(v, out, top):
    jumper_lines(v, out); jumper_marks(v, out)

def label(out, x, y, text, size=12, color="#000", anchor="middle", weight="bold"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}">{text}</text>')

def body_line(v, a, b):
    (x1, y1), (x2, y2) = v.xy(a), v.xy(b)
    return x1, y1, x2, y2

def draw_axial(v, out, d, ref, value, fill, band_end=None, band_color="#111", body_len=2.2 * S, thick=13):
    pins = list(d["pins"].values())
    a, b = pins[0], pins[1]
    x1, y1, x2, y2 = body_line(v, a, b)
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#888" stroke-width="2.5"/>')
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    horiz = abs(y2 - y1) < 1
    bl = min(body_len, (abs(x2 - x1) if horiz else abs(y2 - y1)) - 10)
    w, h = (bl, thick) if horiz else (thick, bl)
    out.append(f'<rect x="{cx-w/2}" y="{cy-h/2}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="#333" stroke-width="1.2"/>')
    if band_end is not None:
        bx, by = v.xy(d["pins"][band_end])
        # band near the cathode end of the body
        if horiz:
            sx = cx + (w / 2 - 6) * (1 if bx > cx else -1)
            out.append(f'<rect x="{sx-3}" y="{cy-h/2}" width="6" height="{h}" fill="{band_color}"/>')
        else:
            sy = cy + (h / 2 - 6) * (1 if by > cy else -1)
            out.append(f'<rect x="{cx-w/2}" y="{sy-3}" width="{w}" height="6" fill="{band_color}"/>')
    lab = d.get("lab")
    if lab == "inside":
        rot = "" if horiz else f' transform="rotate(-90 {cx} {cy})"'
        out.append(f'<text x="{cx}" y="{cy+4}" font-size="10" text-anchor="middle" font-weight="bold" fill="#000"{rot}>{ref}</text>')
    elif horiz:
        label(out, cx, cy - h / 2 - 5, ref)
        label(out, cx, cy + h / 2 + 13, value, 11, "#333", weight="normal")
    elif lab == "left":
        label(out, cx - w / 2 - 4, cy - 2, ref, anchor="end")
        label(out, cx - w / 2 - 4, cy + 12, value, 11, "#333", anchor="end", weight="normal")
    else:
        label(out, cx + w / 2 + 4, cy - 2, ref, anchor="start")
        label(out, cx + w / 2 + 4, cy + 12, value, 11, "#333", anchor="start", weight="normal")

def draw_parts(v, out, focus=None):
    for ref in P:
        i0 = len(out)
        _draw_part(v, out, ref)
        if focus is not None and ref not in focus and P[ref]["kind"] != "header":
            out[i0:] = ['<g opacity="0.16">'] + out[i0:] + ["</g>"]

def _draw_part(v, out, ref):
    holes = pin_nets()
    d = P[ref]
    if True:
        k = d["kind"]
        value = PARTS[ref][1]
        if k == "header":
            return
        if k == "R":
            draw_axial(v, out, d, ref, value + " ohm" if value[-1].isdigit() else value, "#d9b48f")
        elif k == "D":
            draw_axial(v, out, d, ref, "1N4148", "#ffb070", band_end="1", body_len=1.5 * S, thick=14)
        elif k == "Z":
            draw_axial(v, out, d, ref, "zener " + value, "#ff8c5a", band_end="1", body_len=1.5 * S, thick=11)
        elif k == "TVS":
            (x1, y1), (x2, y2) = v.xy(d["pins"]["1"]), v.xy(d["pins"]["2"])
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            out.append(f'<rect x="{cx-11}" y="{cy-13}" width="22" height="26" rx="5" fill="#555" stroke="#222"/>')
            label(out, cx, cy + 4, "TVS", 9, "#fff")
            label(out, cx + 16, cy - 2, "TVS1", anchor="start")
            label(out, cx + 16, cy + 12, "P6KE27CA, standing (either way round)", 10, "#333", "start", "normal")
        elif k == "LED":
            (xk, yk), (xa, ya) = v.xy(d["pins"]["1"]), v.xy(d["pins"]["2"])
            cx, cy = (xk + xa) / 2, (yk + ya) / 2
            out.append(f'<circle cx="{cx}" cy="{cy}" r="19" fill="{d["color"]}" stroke="#333" stroke-width="1.5" opacity="0.9"/>')
            # flat edge on the cathode side
            fx = xk + (xk - xa) * 0.12 if abs(ya - yk) < 1 else xk
            out.append(f'<line x1="{xk - (6 if xk < xa else -6)}" y1="{cy-17}" x2="{xk - (6 if xk < xa else -6)}" y2="{cy+17}" stroke="#000" stroke-width="3"/>')
            label(out, xk, yk + 4, "K", 11, "#000")
            label(out, xa, ya + 4, "A", 11, "#000")
            label(out, cx, cy - 23, ref + " " + PARTS[ref][1].split()[0], 12)
        elif k == "DIP4":
            xs = [v.x(c) for c, _ in d["pins"].values()]; ys = [v.y(r) for _, r in d["pins"].values()]
            x0, x1, y0, y1 = min(xs) - 13, max(xs) + 13, min(ys) + 7, max(ys) - 7
            out.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="3" fill="#2a2a2a" stroke="#000"/>')
            px, py = v.xy(d["pins"]["1"])
            dy = 12 if py < (y0 + y1) / 2 else -12
            dx = 7 if px < (x0 + x1) / 2 else -7
            out.append(f'<circle cx="{px+dx}" cy="{py+dy}" r="4" fill="#fff"/>')
            label(out, (x0 + x1) / 2, (y0 + y1) / 2 + 2, ref, 13, "#fff")
            label(out, (x0 + x1) / 2, (y0 + y1) / 2 + 16, "PC817", 9, "#ddd", weight="normal")
            for pin, h in d["pins"].items():
                label(out, v.x(h[0]) + (9 if v.x(h[0]) > (x0+x1)/2 else -9), v.y(h[1]) + (14 if h[1] == max(r for _, r in d["pins"].values()) else -6), pin, 10, "#fff")
            label(out, x1 + 6, (y0 + y1) / 2 - 10, "dot = pin 1", 10, "#333", "start", "normal")
        elif k == "TO92":
            names = {"Q1": ("E", "B", "C"), "U3": ("GND", "DQ", "VDD")}[ref]
            hs = [v.xy(d["pins"][p]) for p in ("1", "2", "3")]
            mx = sum(h[0] for h in hs) / 3; my = sum(h[1] for h in hs) / 3
            vertical = abs(hs[0][0] - hs[2][0]) < 1
            flat = d["flat"]
            if v.m and flat in ("left", "right"):
                flat = "left" if flat == "right" else "right"
            if vertical:
                sgn = 1 if flat == "right" else -1
                fx = mx + sgn * 0.3 * S
                y0, y1 = my - 1.0 * S, my + 1.0 * S
                sweep = 0 if sgn > 0 else 1
                out.append(f'<path d="M{fx},{y0} A {1.5*S} {1.0*S} 0 0 {sweep} {fx},{y1} Z" fill="#1d1d1d" stroke="#000"/>')
                out.append(f'<line x1="{fx}" y1="{y0}" x2="{fx}" y2="{y1}" stroke="#ccc" stroke-width="3"/>')
                anc = "start" if sgn > 0 else "end"
                lx, ly = fx + sgn * 8, y0 - 4
                label(out, lx, ly, ref, 13, "#000", anc)
                label(out, lx, ly + 14, PARTS[ref][1], 10, "#333", anc, "normal")
                label(out, fx + sgn * 8, y1 + 12, "flat side", 10, "#333", anc, "normal")
                off = (-sgn * 9, 4)
            else:
                sgn = 1 if flat == "down" else -1
                fy = my + sgn * 0.3 * S
                x0, x1 = mx - 1.15 * S, mx + 1.15 * S
                sweep = 1 if sgn > 0 else 0
                out.append(f'<path d="M{x0},{fy} A {1.15*S} {1.1*S} 0 0 {sweep} {x1},{fy} Z" fill="#1d1d1d" stroke="#000"/>')
                out.append(f'<line x1="{x0}" y1="{fy}" x2="{x1}" y2="{fy}" stroke="#ccc" stroke-width="3"/>')
                label(out, mx, my - sgn * 1.25 * S - 4, f"{ref} {PARTS[ref][1]}", 12, "#000", "middle")
                label(out, mx, fy + sgn * 14, "flat side", 10, "#333", "middle", "normal")
                off = (0, -sgn * 9 + 3)
            for p, nm in zip(("1", "2", "3"), names):
                x, y = v.xy(d["pins"][p])
                out.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#c98a3a"/>')
                label(out, x + off[0], y + off[1], nm, 8 if len(nm) > 1 else 11, "#fff") if len(nm) == 1 else label(out, x, y - sgn * 13 + 3, nm, 9, "#fff")
        elif k == "TERM":
            (x1, y1), (x2, y2) = v.xy(d["pins"]["1"]), v.xy(d["pins"]["2"])
            xo = -38 if not v.m else 38
            xa, xb = min(x1, x1 + xo) - 4, max(x1, x1 + xo) + 14
            out.append(f'<rect x="{min(x1-14, x1+xo)}" y="{y1-24}" width="{abs(xo)+28}" height="{y2-y1+48}" rx="4" fill="#2f7fd6" stroke="#174a85" stroke-width="1.5" opacity="0.9"/>')
            for (x, y) in ((x1, y1), (x2, y2)):
                out.append(f'<circle cx="{x}" cy="{y}" r="9" fill="#cfd8e3" stroke="#334"/>')
                out.append(f'<line x1="{x-6}" y1="{y-6}" x2="{x+6}" y2="{y+6}" stroke="#334" stroke-width="2"/>')
            label(out, x1 + 18, y1 - 44, "J1 OT: boiler wires", 12, "#000", "start")
            label(out, x1 + 18, y1 - 31, "(either way round)", 10, "#333", "start", "normal")
        elif k == "PTC":
            (x1, y1), (x2, y2) = v.xy(d["pins"]["1"]), v.xy(d["pins"]["2"])
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            out.append(f'<rect x="{cx-26}" y="{cy-9}" width="52" height="18" rx="9" fill="#f0c419" stroke="#8a6d00"/>')
            label(out, cx, cy + 4, "F1", 11)
            label(out, cx, cy - 14, "PTC fuse (or wire link)", 10, "#333", weight="normal")
        elif k == "TP":
            x, y = v.xy(d["pins"]["1"])
            out.append(f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="#c00" stroke-width="3"/>')
            label(out, x - 13, y + 4, PARTS[ref][1], 11, "#c00", "end")

def header(v, out, top):
    # ESP32 outline + header strips
    for row, pins_names, ref in ((J2_ROW, ESP_RIGHT, "J2"), (J3_ROW_A, ESP_LEFT, "J3")):
        x0, x1 = v.x(HDR_COL(15)), v.x(HDR_COL(1))
        xa, xb = min(x0, x1) - 14, max(x0, x1) + 14
        out.append(f'<rect x="{xa}" y="{v.y(row)-13}" width="{xb-xa}" height="26" rx="3" fill="#111" opacity="{0.85 if top else 0.15}"/>')
        for k in range(1, 16):
            x, y = v.x(HDR_COL(k)), v.y(row)
            used = ref == "J2" and pins_names[k - 1] in ("D22", "D21", "D18", "GND", "3V3")
            out.append(f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="{"#ffcc00" if used else "#666"}"/>')
            if top:
                yy = y + 25 if ref == "J2" else y + 25
                col = "#c00000" if used else "#444"
                out.append(f'<text x="{x}" y="{yy}" font-size="{11 if used else 9}" text-anchor="middle" fill="{col}" '
                           f'font-weight="{"bold" if used else "normal"}" transform="rotate(-90 {x} {yy})">{pins_names[k-1]}</text>' if False else
                           f'<text x="{x}" y="{yy}" font-size="{11 if used else 9}" text-anchor="middle" fill="{col}" font-weight="{"bold" if used else "normal"}">{pins_names[k-1]}</text>')
    if top:
        # ESP32 board outline (52 x 28 mm), antenna right, USB left
        ex0 = v.x(HDR_COL(15)) - 3.2 * S; ex1 = v.x(HDR_COL(1)) + 3.2 * S
        ey0 = v.y(J3_ROW_A) - 0.55 * S; ey1 = v.y(J2_ROW) + 0.55 * S
        out.append(f'<rect x="{ex0}" y="{ey0}" width="{ex1-ex0}" height="{ey1-ey0}" rx="10" fill="#1f3b8a" opacity="0.10" '
                   f'stroke="#1f3b8a" stroke-width="2.5" stroke-dasharray="10 6"/>')
        my = (ey0 + ey1) / 2
        out.append(f'<text x="{(ex0+ex1)/2}" y="{my - 16}" font-size="20" text-anchor="middle" fill="#1f3b8a" font-weight="bold">ESP32 DevKit plugs in here</text>')
        out.append(f'<text x="{(ex0+ex1)/2}" y="{my + 4}" font-size="14" text-anchor="middle" fill="#1f3b8a">chip side up - USB to the LEFT - antenna to the RIGHT</text>')
        out.append(f'<text x="{(ex0+ex1)/2}" y="{my + 22}" font-size="13" text-anchor="middle" fill="#1f3b8a">(boiler parts under it, on bottom side)</text>')
        out.append(f'<text x="{ex0+8}" y="{ey0 + 16}" font-size="13" fill="#1f3b8a" font-weight="bold">USB</text>')
        out.append(f'<text x="{ex1-8}" y="{ey0 + 16}" font-size="13" text-anchor="end" fill="#1f3b8a" font-weight="bold">antenna</text>')
        out.append(f'<text x="{v.x(HDR_COL(15))-18}" y="{v.y(J2_ROW)+4}" font-size="12" text-anchor="end" font-weight="bold">J2</text>')
        out.append(f'<text x="{v.x(HDR_COL(15))-18}" y="{v.y(J3_ROW_A)+4}" font-size="12" text-anchor="end" font-weight="bold">J3</text>')

def pad_labels(v, out):
    for h, (ref, pin, net) in pin_nets().items():
        if ref in ("J2", "J3") and not net:
            continue
        x, y = v.xy(h)
        out.append(f'<text x="{x}" y="{y-8}" font-size="8.5" text-anchor="middle" fill="#003a8c" font-weight="bold">{ref}.{pin}</text>')

def legend(v, out, mirrored):
    y = M + 20 + ROWS * S + 55
    x = M
    if mirrored:
        items = ["coloured bar = bare wire (one colour per connection).   filled dot = a part leg: solder here.  white ring = wire only passes over: no need to solder",
                 "thin black line = insulated wire, lies across the bare wires, soldered at both black dots",
                 "blue text = which part leg comes through that hole"]
    else:
        items = ["dashed line = bare wire on the bottom (see bottom view)",
                 "black band on a diode = cathode (K)",
                 "LED: long leg = A, flat edge / short leg = K",
                 "U1/U2: dot = pin 1",
                 "D1-D4 = 1N4148 (bridge)"]
    for i, t in enumerate(items):
        out.append(f'<text x="{x if mirrored else x + (i % 2) * 380}" y="{y + (i if mirrored else i // 2) * 18}" font-size="12" fill="#333">- {t}</text>')

def render(mirrored, focus=None, step_title=None, show_jumper=True):
    v = View(mirrored)
    out = []
    board(v, out)
    if mirrored:
        header(v, out, False)
        jumper_lines(v, out)
        wires(v, out, True)
        jumper_marks(v, out)
        pad_labels(v, out)
        title = "BOTTOM (solder side) - MIRRORED: board flipped left-to-right"
    else:
        header(v, out, True)
        wires(v, out, False)
        draw_parts(v, out, focus)
        if show_jumper:
            jumpers(v, out, True)
        title = step_title or "TOP (component side) - dashed lines = bare wire underneath"
    legend(v, out, mirrored)
    w = 2 * M + COLS * S + 40
    h = M + 20 + ROWS * S + 120
    if mirrored:
        net_key(out, h + 15)
        h += 100
    return svg_doc(w, h, "\n".join(out), title), w, h

NETCOLOR = {
    # boiler side
    "VB+": "#d62728", "VB-": "#3b3b98", "OT1": "#e377c2", "OT2": "#8c564b",
    "NODE_B": "#ff7f0e", "NODE_C": "#8a8a00", "NODE_D": "#0fa5b8", "NODE_U1E": "#2ca02c",
    # ESP32 side
    "GND": "#607d8b", "3V3": "#c2185b", "GPIO21": "#1f77b4", "GPIO22": "#9467bd",
    "GPIO18": "#00897b", "U1_A": "#e65100", "LED1_A": "#43a047", "LED2_A": "#b8860b",
}

def net_wires(v, out):
    """bottom wires seen through the board, one strong colour per connection"""
    for net, poly in W:
        pts = " ".join(f"{v.x(c)},{v.y(r)}" for c, r in poly)
        out.append(f'<polyline points="{pts}" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
    for net, poly in W:
        pts = " ".join(f"{v.x(c)},{v.y(r)}" for c, r in poly)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{NETCOLOR[net]}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>')
    for h, (ref, pin, net) in pin_nets().items():
        if net:
            out.append(f'<circle cx="{v.x(h[0])}" cy="{v.y(h[1])}" r="6" fill="{NETCOLOR[net]}" stroke="#fff" stroke-width="1.5"/>')

def net_key(out, y):
    x = M
    items = sorted(NETCOLOR.items(), key=lambda kv: (kv[0] not in BOILER_NETS, kv[0]))
    for i, (net, col) in enumerate(items):
        cx = x + (i % 8) * 122; cy = y + (i // 8) * 26
        out.append(f'<rect x="{cx}" y="{cy-8}" width="30" height="8" rx="3" fill="{col}"/>')
        out.append(f'<text x="{cx+38}" y="{cy}" font-size="13" fill="#111">{net}</text>')
    out.append(f'<text x="{x}" y="{y+56}" font-size="13" fill="#444">top row = boiler side, bottom row = ESP32 side. '
               f'Coloured = bare wires on the bottom.</text>')
    out.append(f'<text x="{x}" y="{y+76}" font-size="13" fill="#444">Thin black line with a tag = insulated wire, also on the bottom: lay it across the bare wires, solder only its two ends.</text>')

def render_clean(focus, step_title, show_jumper=False, wires_too=False):
    """Minimal image: board grid + the given parts (+ coloured wires if wires_too)."""
    v = View(False)
    out = []
    # board background
    W_, H_ = COLS * S, ROWS * S
    x0, y0 = M, M + 20
    out.append(f'<rect x="{x0}" y="{y0}" width="{W_}" height="{H_}" rx="8" fill="#f5eed6" stroke="#8a7a45" stroke-width="2"/>')
    # lighter gap band
    gy0 = v.y(GAP_ROWS[0]) - S / 2
    out.append(f'<rect x="{x0}" y="{gy0}" width="{W_}" height="{2*S}" fill="#ffe0e0" opacity="0.5"/>')
    # holes
    for c in range(COLS):
        for r in range(ROWS):
            out.append(f'<circle cx="{v.x(c)}" cy="{v.y(r)}" r="4" fill="#c98a3a" opacity="0.4"/>')
    # column / row labels
    for c in range(COLS):
        out.append(f'<text x="{v.x(c)}" y="{y0 - 8}" font-size="13" text-anchor="middle" fill="#888">{COLNAMES[c]}</text>')
        out.append(f'<text x="{v.x(c)}" y="{y0 + H_ + 18}" font-size="13" text-anchor="middle" fill="#888">{COLNAMES[c]}</text>')
    for r in range(ROWS):
        out.append(f'<text x="{x0 - 8}" y="{v.y(r)+4}" font-size="12" text-anchor="end" fill="#888">{r+1}</text>')
        out.append(f'<text x="{x0 + W_ + 8}" y="{v.y(r)+4}" font-size="12" text-anchor="start" fill="#888">{r+1}</text>')
    # header strips (just the black bars, minimal)
    for row in (J2_ROW, J3_ROW_A):
        hx0, hx1 = v.x(HDR_COL(15)), v.x(HDR_COL(1))
        xa, xb = min(hx0, hx1) - 14, max(hx0, hx1) + 14
        out.append(f'<rect x="{xa}" y="{v.y(row)-10}" width="{xb-xa}" height="20" rx="3" fill="#222" opacity="0.15"/>')
    # insulated wires are on the bottom: under the bare tracks and under the parts
    if show_jumper:
        jumper_lines(v, out)
    if wires_too:
        net_wires(v, out)
    if show_jumper:
        jumper_marks(v, out)
    # only the focused parts, full colour
    if focus:
        for ref in P:
            if ref in focus:
                _draw_part(v, out, ref)
    w = 2 * M + COLS * S + 160
    h = M + 20 + ROWS * S + 60
    if wires_too:
        net_key(out, h + 4)
        h += 100
    return svg_doc(w, h, "\n".join(out), step_title), w, h

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

def to_png(svg_path, png_path, w, h):
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size={w},{h}",
                    f"--screenshot={png_path}", "file://" + os.path.abspath(svg_path)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

os.makedirs(OUT, exist_ok=True)
pngs = []
for nm, mir in (("top", False), ("bottom", True)):
    p = os.path.join(OUT, nm + ".svg")
    doc, w, h = render(mir)
    open(p, "w").write(doc)
    pngs.append(os.path.join(OUT, nm + ".png"))
    to_png(p, pngs[-1], w, h)
subprocess.run(["magick", pngs[0], pngs[1], "+append", os.path.join(OUT, "top+bottom.png")], check=True)

# clean view: all parts on a quiet board, no wires
ALL_PARTS = {ref for ref in P if P[ref]["kind"] != "header"}
p = os.path.join(OUT, "parts.svg")
doc, w, h = render_clean(ALL_PARTS, "All parts (component side) - black lines = insulated wires on the BOTTOM", show_jumper=True)
open(p, "w").write(doc)
to_png(p, os.path.join(OUT, "parts.png"), w, h)
# placement only: every part, no wires at all
p = os.path.join(OUT, "placement.svg")
doc, w, h = render_clean(ALL_PARTS, "Placement: where every part goes (no wires)", show_jumper=False)
open(p, "w").write(doc)
to_png(p, os.path.join(OUT, "placement.png"), w, h)

# joint view: parts + coloured bottom wires + top wires, all in one picture
p = os.path.join(OUT, "joint.svg")
doc, w, h = render_clean(ALL_PARTS, "Whole board, seen from the top: parts + all wires underneath", show_jumper=True, wires_too=True)
open(p, "w").write(doc)
to_png(p, os.path.join(OUT, "joint.png"), w, h)
print("wrote", os.path.abspath(OUT))
