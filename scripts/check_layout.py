"""Check the perfboard layout against the netlist, net by net.

- every hole holds at most one lead
- bottom wires + top jumpers + part pins form exactly the nets of netlist.py
- nothing in the isolation gap rows, no boiler net touches an ESP32 net
- the alternative J3 row is kept free
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from layout import P, W, JUMPERS, expand, pin_nets, name, GAP_ROWS, J3_ROW_B, HDR_COL, COLS, ROWS
from netlist import nets as want_nets, BOILER_NETS, ESP_NETS

errors = []
holes = pin_nets()

parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
def union(a, b):
    parent[find(a)] = find(b)

used = set(holes)
wire_holes = {}
for net, poly in W:
    run = expand(poly)
    for h in run:
        c, r = h
        if not (0 <= c < COLS and 0 <= r < ROWS):
            errors.append(f"wire {net} leaves the board at {h}")
        wire_holes.setdefault(h, set()).add(net)
    for a, b in zip(run, run[1:]):
        union(a, b)
    used.update(run)
for net, a, b in JUMPERS:
    union(a, b)
    used.update([a, b])
    for h in (a, b):
        if h in holes and holes[h][2] != net:
            errors.append(f"jumper end {name(h)} lands on {holes[h][0]}.{holes[h][1]}")
        if h not in holes and h not in wire_holes:
            errors.append(f"jumper end {name(h)} is not connected to anything")

# isolation gap and the spare J3 row
for h in used:
    if h[1] in GAP_ROWS:
        errors.append(f"{name(h)} is in the isolation gap")
if J3_ROW_B is not None:
    for k in range(1, 16):
        h = (HDR_COL(k), J3_ROW_B)
        if h in used:
            errors.append(f"{name(h)} must stay free (alternative J3 position)")

# build nets from connectivity
groups = {}
for h, (ref, pin, net) in holes.items():
    groups.setdefault(find(h), []).append((ref, pin, net))
got = {}
for g, members in groups.items():
    labelled = {n for _, _, n in members if n}
    unlabelled = [f"{r}.{p}" for r, p, n in members if not n]
    if len(labelled) > 1:
        errors.append(f"SHORT: nets {sorted(labelled)} are connected together")
    if labelled and unlabelled:
        errors.append(f"SHORT: {sorted(labelled)} touches unused pins {unlabelled}")
    if not labelled and len(unlabelled) > 1:
        errors.append(f"unused pins connected together: {unlabelled}")
    for n in labelled:
        got.setdefault(n, []).append(sorted(f"{r}.{p}" for r, p, nn in members if nn == n))
    if labelled & BOILER_NETS and labelled & ESP_NETS:
        errors.append(f"ISOLATION BROKEN: {sorted(labelled)}")

# wires must carry the net they claim
for h, ns in wire_holes.items():
    g = find(h)
    labelled = {n for _, _, n in groups.get(g, []) if n}
    for n in ns:
        if labelled and n not in labelled:
            errors.append(f"wire marked {n} at {name(h)} is really on {sorted(labelled)}")

# neighbouring holes (left/right/up/down) must not carry different copper,
# except a part's own neighbouring legs (header pins, transistor legs, ...)
def owner(h):
    if h in holes:
        ref, pin, net = holes[h]
        return net or f"{ref}.{pin}", ref
    if h in wire_holes:
        return next(iter(wire_holes[h])), None
    for net, a, b in JUMPERS:
        if h in (a, b):
            return net, None
    return None, None
adjacent = []
for h in sorted(used):
    for d in ((1, 0), (0, 1)):
        n = (h[0] + d[0], h[1] + d[1])
        if n not in used:
            continue
        (na, ra), (nb, rb) = owner(h), owner(n)
        if na != nb and not (ra and ra == rb):
            errors.append(f"NEIGHBOURS: {name(h)} ({na}) touches {name(n)} ({nb})")

# isolation distance: no boiler copper among the 8 neighbours of ESP32 copper
# (unused ESP32 header pins count as ESP32 copper)
def side(h):
    n, _ = owner(h)
    if n is None:
        return None
    return "boiler" if n in BOILER_NETS else "esp"
for h in sorted(used):
    if side(h) != "boiler":
        continue
    for dc in (-1, 0, 1):
        for dr in (-1, 0, 1):
            n = (h[0] + dc, h[1] + dr)
            if n in used and side(n) == "esp":
                errors.append(f"ISOLATION: boiler {name(h)} is right next to ESP32 {name(n)}")

for net, pins in sorted(want_nets().items()):
    frags = got.get(net, [])
    if len(frags) != 1:
        errors.append(f"OPEN: net {net} is split into {len(frags)} pieces: {frags}")
    elif set(frags[0]) != set(pins):
        errors.append(f"net {net}: want {sorted(pins)} got {frags[0]}")
    else:
        print(f"ok  {net:9s} {' '.join(frags[0])}")

if errors:
    print("\n".join("ERR " + e for e in errors))
    sys.exit(1)
print(f"\nLAYOUT OK: all {len(want_nets())} nets connected exactly as the netlist, no shorts, gap rows empty.")
