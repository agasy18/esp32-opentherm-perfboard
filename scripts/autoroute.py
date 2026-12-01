"""Route the wires for the placement in layout.py and write scripts/layout_wires.py.

Rules (the same ones check_layout.py enforces):
- bare wires run on the bottom along holes, straight, with 90-degree bends
- a hole carries one net, and none of its 4 neighbours may carry a different net
- boiler copper and ESP32 copper never come closer than one empty hole
  (no boiler hole among the 8 neighbours of an ESP32 hole)
- boiler nets stay in their zone, ESP32 nets in theirs (layout.zone(net, hole))
- where a bare wire can't get through, the cut-off part of the net is joined
  by an insulated wire on TOP (only when needed)
Nets are tried in many orders, then improved by rip-up and reroute; the result\nwith fewest top wires, then shortest, wins.
"""
import heapq, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
import layout as L
from netlist import PARTS, BOILER_NETS

D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
D8 = D4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))

def side(net):
    return "B" if net in BOILER_NETS else "E"     # NC header pins count as ESP32 side

def base_occ():
    occ, terms = {}, {}
    for ref, d in L.P.items():
        pinmap = PARTS[ref][2]
        for pin, h in d["pins"].items():
            net = pinmap.get(pin) or f"NC:{ref}.{pin}"
            occ[h] = net
            if not net.startswith("NC:"):
                terms.setdefault(net, []).append(h)
    return occ, terms

def make_ok(net, occ, body):
    s = side(net)
    def ok(h, end=True):
        c, r = h
        if not (0 <= c < L.COLS and 0 <= r < L.ROWS):
            return False
        o = occ.get(h)
        if o == net:
            return True
        if o is not None or not L.zone(net, h):
            return False
        if end and h in body:          # a leg can't go where a part body sits... but a bottom wire can
            pass
        for dc, dr in D4:
            n = occ.get((c + dc, r + dr))
            if n is not None and n != net:
                return False
        for dc, dr in D8:
            n = occ.get((c + dc, r + dr))
            if n is not None and side(n) != s:
                return False
        return True
    return ok

def route_net(net, terms, occ, body, allow_jump):
    """Bare-wire Steiner tree. If a terminal can't be reached, it starts its own
    island (allow_jump) - islands are joined later by insulated wires on top."""
    ok = make_ok(net, occ, body)
    pinholes = set(terms)
    comps = [{terms[0]}]
    segs = []
    while True:
        done = set().union(*comps)
        todo = [t for t in terms if t not in done]
        if not todo:
            break
        goal = set(todo)
        pq, seen, prev = [], set(), {}
        for i, comp in enumerate(comps):
            for h in comp:
                heapq.heappush(pq, (0, h, -1, None, i))
        found = None
        while pq:
            cost, h, d, p, ci = heapq.heappop(pq)
            if (h, d) in seen:
                continue
            seen.add((h, d)); prev[(h, d)] = p
            if h in goal:
                found = (h, d); break
            for nd, (dc, dr) in enumerate(D4):
                n = (h[0] + dc, h[1] + dr)
                if ok(n):
                    heapq.heappush(pq, (cost + 1 + (3 if d not in (-1, nd) else 0), n, nd, (h, d), ci))
        if not found:
            if not allow_jump:
                return None
            comps.append({todo[0]}); continue
        path, s = [], found
        while s is not None:
            path.append(s[0]); s = prev[s]
        path.reverse()
        if len(path) > 1:
            segs.append(path)
        start = path[0]
        comp = next(c for c in comps if start in c)
        for h in path:
            occ[h] = net; comp.add(h)
    # join islands with top wires: nearest holes, chained
    jumps = []
    while len(comps) > 1:
        a = comps[0]; best = None
        for j, b in enumerate(comps[1:], 1):
            for x in a:
                for y in b:
                    # a top wire needs its own hole: avoid holes that hold a part leg
                    dd = abs(x[0] - y[0]) + abs(x[1] - y[1]) + 50 * ((x in pinholes) + (y in pinholes))
                    if best is None or dd < best[0]:
                        best = (dd, x, y, j)
        _, x, y, j = best
        jumps.append((x, y)); a |= comps.pop(j)
    return segs, jumps

def corners(path):
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            out.append(b)
    out.append(path[-1])
    return out

def route_order(order, occ, terms, res):
    """route the nets in order on occ (mutated); store results in res[net] = (segs, jumps)"""
    for net in order:
        t = terms.get(net, [])
        if len(t) < 2:
            continue
        res[net] = route_net(net, t, occ, set(), True)

def cost(res):
    return (sum(len(j) for _, j in res.values()), sum(len(p) for s, _ in res.values() for p in s))

def build_occ(pins_occ, res, skip=()):
    occ = dict(pins_occ)
    for net, (segs, _) in res.items():
        if net in skip:
            continue
        for p in segs:
            for h in p:
                occ[h] = net
    return occ

def blockers(net, terms, pins_occ, res):
    """nets whose wires sit where `net` would like to run"""
    occ = build_occ(pins_occ, {})
    segs, _ = route_net(net, terms[net], occ, set(), True)
    want = {h for p in segs for h in p}
    s = side(net); out = set()
    for other, (osegs, _) in res.items():
        if other == net:
            continue
        for p in osegs:
            for h in p:
                if pins_occ.get(h) == other:
                    continue
                near = D8 if side(other) != s else D4
                if h in want or any((h[0] + dc, h[1] + dr) in want for dc, dr in near):
                    out.add(other)
    return out

def rip_up_reroute(pins_occ, terms, res, rnd, iters):
    """repeatedly take a net that still needs a top wire, pull out the wires in
    its way, route it first, then put the others back; keep the change if the
    board did not get worse"""
    best = cost(res)
    for _ in range(iters):
        bad = [n for n, (_, j) in res.items() if j]
        n = rnd.choice(bad) if bad and rnd.random() < 0.85 else rnd.choice(list(res))
        rip = blockers(n, terms, pins_occ, res)
        if rnd.random() < 0.3:
            rip.add(rnd.choice(list(res)))
        rip.discard(n)
        new = {k: v for k, v in res.items() if k not in rip and k != n}
        occ = build_occ(pins_occ, new)
        route_order([n] + rnd.sample(sorted(rip), len(rip)), occ, terms, new)
        c = cost(new)
        if c <= best:
            best, res = c, new
            if c[0] == 0:
                pass
    return res

def solve(tries=40, iters=400, seed=7, nets=None):
    pins_occ, terms = base_occ()
    allnets = [n for n in terms if len(terms[n]) > 1 and (nets is None or n in nets)]
    rnd = random.Random(seed)
    best = None
    for k in range(tries):
        order = sorted(allnets, key=lambda n: -len(terms[n])) if k == 0 else rnd.sample(allnets, len(allnets))
        res = {}
        route_order(order, dict(pins_occ), terms, res)
        res = rip_up_reroute(pins_occ, terms, res, rnd, iters)
        if best is None or cost(res) < cost(best):
            best = res
    return best

def main(tries=40, iters=400):
    res = solve(tries, iters)
    W, J, total = [], [], 0
    for net in sorted(res):
        segs, jumps = res[net]
        for p in segs:
            W.append((net, corners(p))); total += len(p)
        for a, b in jumps:
            J.append((net, a, b))
    out = os.path.join(os.path.dirname(__file__), "layout_wires.py")
    with open(out, "w") as f:
        f.write('"""Generated by autoroute.py - do not edit by hand."""\nW = [\n')
        for net, poly in W:
            f.write(f"    ({net!r}, {poly!r}),\n")
        f.write("]\nJUMPERS = [\n")
        for net, a, b in J:
            f.write(f"    ({net!r}, {a!r}, {b!r}),\n")
        f.write("]\n")
    print(f"routed: {len(W)} bare wires ({total} holes), {len(J)} top wires: {J}")

if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:]))
