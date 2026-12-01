"""Draw-routes for the insulated wires: paths through the gaps BETWEEN holes,
so a black line crosses a bare track at right angles instead of lying on it.

Works on a doubled grid: hole (c, r) is point (2c, 2r). Odd coordinates are the
gaps between holes. A point between two holes that a bare wire joins is a
"track crossing" and costs extra; running through the same gap as another
insulated wire costs a lot.
Returns {index of jumper: [(col, row) as floats, ...]} in board coordinates.
"""
import heapq
from layout import W, JUMPERS, expand, pin_nets, COLS, ROWS, BOILER_ROWS, ESP_ROWS
from netlist import BOILER_NETS

STEP, BEND, CROSS, SHARED, NEAR_PAD = 1, 3, 8, 60, 1

def _track_points():
    pts = set()
    for _, poly in W:
        hs = expand(poly)
        for (c0, r0), (c1, r1) in zip(hs, hs[1:]):
            pts.add((c0 + c1, r0 + r1))
    return pts

def _route(a, b, ylo, yhi, tracks, used):
    A, B = (2 * a[0], 2 * a[1]), (2 * b[0], 2 * b[1])
    ok = lambda p: 0 <= p[0] <= 2 * COLS - 2 and ylo <= p[1] <= yhi and not (p[0] % 2 == 0 and p[1] % 2 == 0)
    def cost(p):
        c = STEP
        if p in tracks: c += CROSS
        if p in used: c += SHARED
        if (p[0] % 2) != (p[1] % 2): c += NEAR_PAD   # gap between two holes (not a 4-hole centre)
        return c
    D8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
    D4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    pq, best, prev = [], {}, {}
    for d in D8:
        p = (A[0] + d[0], A[1] + d[1])
        if ok(p):
            s = (p, None)
            best[s] = cost(p); prev[s] = None
            heapq.heappush(pq, (best[s], p, None))
    goal = None
    while pq:
        g, p, d = heapq.heappop(pq)
        if g > best.get((p, d), 1e9): continue
        if max(abs(p[0] - B[0]), abs(p[1] - B[1])) == 1:
            goal = (p, d); break
        for nd in D4:
            q = (p[0] + nd[0], p[1] + nd[1])
            if not ok(q): continue
            ng = g + cost(q) + (BEND if d is not None and nd != d else 0)
            if ng < best.get((q, nd), 1e9):
                best[(q, nd)] = ng; prev[(q, nd)] = (p, d)
                heapq.heappush(pq, (ng, q, nd))
    if goal is None:
        return None
    path, s = [], goal
    while s is not None:
        path.append(s[0]); s = prev[s]
    return [A] + path[::-1] + [B]

def _simplify(pts):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[i], pts[i + 1]
        if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
            out.append(b)
    out.append(pts[-1])
    return out

_CACHE = None
def routes():
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    tracks, used, res = _track_points(), set(), {}
    order = sorted(range(len(JUMPERS)), key=lambda i: abs(JUMPERS[i][1][0] - JUMPERS[i][2][0]) + abs(JUMPERS[i][1][1] - JUMPERS[i][2][1]))
    for i in order:
        net, a, b = JUMPERS[i]
        rows = BOILER_ROWS if net in BOILER_NETS else ESP_ROWS
        ylo = 2 * min(rows) - 1 if net in BOILER_NETS else 2 * min(rows) + 1
        yhi = min(2 * max(rows) + 1, 2 * ROWS - 2)
        p = _route(a, b, ylo, yhi, tracks, used)
        if p is None:
            res[i] = [a, b]; continue
        used.update(p[1:-1])
        res[i] = [(x / 2, y / 2) for x, y in _simplify(p)]
    _CACHE = res
    return res
