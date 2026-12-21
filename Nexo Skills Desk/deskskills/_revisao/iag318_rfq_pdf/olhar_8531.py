# -*- coding: utf-8 -*-
import re, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.stdout = open(os.path.join(AQUI, "_m3.txt"), "w", encoding="utf-8")
d = open(os.path.join(AQUI, "live/8531/PARSE_Dossie.txt"), encoding="utf-8").read()
k = d.find('out["dossie_json"]'); print(d[k:k+2600])
for m in re.finditer(r'"versoes"', d):
    print("\n-- props", d[m.start()-1500:m.start()+300]); break
s = open(os.path.join(AQUI, "live/8531/PARSE_Page_Html.txt"), encoding="utf-8").read()
k = s.find("var h='<div class=\"ptd-h\"><span>Parecer"); print("\n== parecer render\n", s[k:k+2800])
for n in ["function W(", "function cx(", "function nxQ(", "W95=", "function rodadaCardHtml", "function fmoney", "async function renderParecer", "function renderParecer"]:
    k = s.find(n); print("\n==", n, k, s[k:k+450] if k >= 0 else "")
print("btn anchor count", s.count('id="fs_dossie_btn"'))
