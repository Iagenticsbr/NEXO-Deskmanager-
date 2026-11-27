import re, json
html = open("b1_live/8195__PARSE_Page_Html.txt", encoding="utf-8").read()

def extract(fnname):
    i = html.find("function " + fnname + "(")
    assert i >= 0, fnname
    # brace match from first {
    j = html.find("{", i)
    depth = 0; k = j
    instr = None
    while k < len(html):
        ch = html[k]
        if instr:
            if ch == "\\": k += 2; continue
            if ch == instr: instr = None
        else:
            if ch in "'\"": instr = ch
            elif ch == "{": depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return html[i:k+1], i, k+1
        k += 1
    raise RuntimeError("no match " + fnname)

for fn in ("renderMapaTab", "renderOC", "mapaCta"):
    src, a, b = extract(fn)
    open("b2_fn_%s.txt" % fn, "w", encoding="utf-8").write(src)
    print("%s: %d bytes  [%d..%d]" % (fn, len(src), a, b))
