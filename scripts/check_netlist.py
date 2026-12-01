"""Compare KiCad's exported netlist (docs/netlist.net) with netlist.py."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find
from netlist import nets
root = parse(open(os.path.join(os.path.dirname(__file__), "..", "docs", "netlist.net")).read())[0]
kicad = {}
for n in find(find(root, "nets")[0], "net"):
    name = find(n, "name")[0][1].lstrip("/")
    nodes = {f"{find(x,'ref')[0][1]}.{find(x,'pin')[0][1]}" for x in find(n, "node") if not find(x,'ref')[0][1].startswith("#")}
    if name.startswith("unconnected-"):
        continue
    kicad[name] = nodes
want = {k: set(v) for k, v in nets().items()}
ok = True
for k in sorted(set(want) | set(kicad)):
    if want.get(k) != kicad.get(k):
        ok = False
        print("MISMATCH", k, "want", sorted(want.get(k, [])), "kicad", sorted(kicad.get(k, [])))
print("ALL NETS MATCH" if ok else "FAIL", len(kicad), "nets")
