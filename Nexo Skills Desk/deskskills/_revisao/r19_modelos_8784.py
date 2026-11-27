# -*- coding: utf-8 -*-
"""R19: grava os modelos de fornecedores e centros de custo EXATAMENTE como o botao 'Baixar modelo' do 8784 ao vivo gera (lidos do HTML puxado)."""
import os, re, sys, json
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live", "blocos")
DEST = sys.argv[1]
h = open(os.path.join(D, "8784__PARSE_Page_Html.txt"), encoding="utf-8").read()
for fn, nome in (("modeloCSV", "modelo-fornecedores.csv"), ("modeloCSVCentros", "modelo-centros-custo.csv")):
    m = re.search(r"function %s\(\)\{var blob=new Blob\(\['(.*?)'\]" % fn, h, re.S)
    s = m.group(1).replace("\\uFEFF", "\ufeff").replace("\\n", "\n")
    open(os.path.join(DEST, nome), "w", encoding="utf-8", newline="").write(s)
    print(nome, repr(s))
