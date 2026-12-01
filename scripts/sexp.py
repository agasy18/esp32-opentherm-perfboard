"""Tiny S-expression reader/writer for KiCad files."""
import re

_tok = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))')

class Sym(str):
    """Unquoted atom."""

def parse(text):
    stack, cur, pos = [], [], 0
    while True:
        m = _tok.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        o, c, s, a = m.groups()
        if o:
            stack.append(cur); cur = []
        elif c:
            done = cur; cur = stack.pop(); cur.append(done)
        elif s is not None:
            cur.append(s[1:-1].replace('\\"', '"').replace('\\\\', '\\'))
        elif a is not None:
            cur.append(Sym(a))
    return cur

def dump(x, ind=0):
    if isinstance(x, list):
        if not x:
            return "()"
        simple = all(not isinstance(i, list) for i in x)
        if simple:
            return "(" + " ".join(dump(i) for i in x) + ")"
        out = "(" + dump(x[0])
        for i in x[1:]:
            if isinstance(i, list):
                out += "\n" + "\t" * (ind + 1) + dump(i, ind + 1)
            else:
                out += " " + dump(i)
        return out + "\n" + "\t" * ind + ")"
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, (int, float)):
        return f"{x:g}" if isinstance(x, float) else str(x)
    return '"' + str(x).replace('\\', '\\\\').replace('"', '\\"') + '"'

def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]
