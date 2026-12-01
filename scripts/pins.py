import sys, copy
sys.path.insert(0, sys.argv[0].rsplit('/',1)[0])
from sexp import parse, find
LIB="/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"
def load(lib, name):
    root = parse(open(LIB+lib+".kicad_sym").read())[0]
    for s in find(root, "symbol"):
        if s[1] == name:
            ext = find(s, "extends")
            return s, (ext[0][1] if ext else None), root
for lib,name in [("Device","R"),("Device","D"),("Device","D_Zener"),("Device","LED"),("Device","D_TVS"),("Device","Polyfuse"),("Isolator","PC817"),("Transistor_BJT","2N3906"),("Connector","Screw_Terminal_01x02"),("Connector","TestPoint"),("Connector_Generic","Conn_01x15")]:
    s, ext, root = load(lib, name)
    base = s
    if ext:
        base = [x for x in find(root,"symbol") if x[1]==ext][0]
    pins=[]
    for sub in find(base,"symbol"):
        for p in find(sub,"pin"):
            at=find(p,"at")[0]; num=find(p,"number")[0][1]; nm=find(p,"name")[0][1]
            pins.append((num,nm,p[1],at[1:]))
    print(lib,name,"extends",ext, pins[:6], len(pins))
