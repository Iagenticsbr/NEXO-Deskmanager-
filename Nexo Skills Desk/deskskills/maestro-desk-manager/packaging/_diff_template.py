"""Compara offline o template novo do IAG-39 (_form_template.html) com o template
VIVO (decodificado de CST_FORM_TEMPLATE_LZSS no _8238_live). Nao envia nada.
Mostra tamanhos, se placeholders estao preservados, e um diff resumido.
"""
import json, difflib
from _lzss import compress, decode_template

fluxo = json.load(open("_8238_live/_fluxo_full.json", encoding="utf-8"))
cst = next(c for c in fluxo["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
vivo = decode_template(cst["value"])
novo = open("_form_template.html", encoding="utf-8").read()

print("VIVO_HTML_LEN", len(vivo))
print("NOVO_HTML_LEN", len(novo))
print("IGUAIS", vivo == novo)

# placeholders obrigatorios preservados no novo?
PH = ["__USER_NAME_HTML__","__USER_EMAIL_HTML__","__MAESTRO_URL_JSON__",
      "__CONTEXT_TOKEN_JSON__","__CATEGORIES_JSON__","__USER_NAME_ATTR__",
      "__USER_EMAIL_ATTR__","__CLIENT_NAME_ATTR__","__USER_COSTCENTER_ATTR__"]
for ph in PH:
    print("PH %-28s vivo=%s novo=%s" % (ph, ph in vivo, ph in novo))

# round-trip do novo
nb = compress(novo)
print("ROUNDTRIP_NOVO_OK", decode_template(nb) == novo)
print("NOVO_B64_CONST_LEN", len(nb), "(vivo=%d)" % len(cst["value"]))

# diff resumido (quantas linhas mudaram)
vl = vivo.splitlines(); nl = novo.splitlines()
sm = difflib.SequenceMatcher(None, vl, nl)
ops = [op for op in sm.get_opcodes() if op[0] != "equal"]
print("BLOCOS_DIFF", len(ops))
for tag, i1, i2, j1, j2 in ops[:12]:
    print("  %-7s vivo[%d:%d] novo[%d:%d]" % (tag, i1, i2, j1, j2))
