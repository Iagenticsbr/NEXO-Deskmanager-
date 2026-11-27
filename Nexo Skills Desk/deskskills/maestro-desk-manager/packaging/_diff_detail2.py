import json, difflib
from _lzss import decode_template
fluxo = json.load(open("_8238_live/_fluxo_full.json", encoding="utf-8"))
cst = next(c for c in fluxo["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
vivo = decode_template(cst["value"]).splitlines()
novo = open("_form_template.html", encoding="utf-8").read().splitlines()
sm = difflib.SequenceMatcher(None, vivo, novo)
out = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal": continue
    out.append("=== %s vivo[%d:%d] novo[%d:%d] ===" % (tag.upper(), i1, i2, j1, j2))
    for ln in vivo[i1:i2]: out.append("VIVO| " + ln)
    for ln in novo[j1:j2]: out.append("NOVO| " + ln)
open("_iag39_diff.txt", "w", encoding="utf-8").write("\n".join(out))
print("escrito", len(out), "linhas")
