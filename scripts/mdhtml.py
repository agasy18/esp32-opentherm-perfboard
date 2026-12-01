"""Tiny markdown -> HTML converter for the build-guide sections in the PDF.
Handles only what gen_build.py writes: headings, tables, images, lists, checklists, paragraphs."""
import html, re

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"&lt;(https?://[^&]+)&gt;", r'<a href="\1">\1</a>', t)
    return t

def md_to_html(md, img_prefix=""):
    out, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")]); i += 1
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr>")
            for r in rows[2:]:
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            out.append("</table>"); continue
        m = re.match(r"!\[(.*)\]\((.*)\)", l)
        if m:
            out.append(f'<p class="img"><img src="{img_prefix}{m.group(2)}" alt="{m.group(1)}"></p>')
        elif l.startswith("#"):
            n = len(l) - len(l.lstrip("#"))
            out.append(f"<h{n}>{inline(l[n:].strip())}</h{n}>")
        elif l.startswith("- [ ] "):
            out.append(f'<div class="chk">☐ {inline(l[6:])}</div>')
        elif l.startswith("- "):
            out.append(f"<ul><li>{inline(l[2:])}</li></ul>")
        elif re.match(r"^\s+- ", l):
            out.append(f'<ul class="sub"><li>{inline(l.strip()[2:])}</li></ul>')
        elif re.match(r"^\d+\. ", l):
            out.append(f"<p class='step'>{inline(l)}</p>")
        elif l.strip():
            para = [l]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(\||#|!\[|- |\s+- |\d+\. )", lines[i + 1]):
                i += 1; para.append(lines[i])
            out.append(f"<p>{inline(' '.join(para))}</p>")
        i += 1
    return "".join(out)

def sections(md):
    """Split BUILD.md into {'2': (title, body_md), ...} keyed by the number before the dot."""
    res = {}
    for chunk in re.split(r"^## ", md, flags=re.M)[1:]:
        title, _, body = chunk.partition("\n")
        key = title.split(".")[0] if title[0].isdigit() else title
        res[key] = (title.strip(), body.strip())
    return res
