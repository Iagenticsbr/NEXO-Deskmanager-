# -*- coding: utf-8 -*-
import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8784")
h = {x["name"]: x for x in f["config"]}["PARSE_Page_Html"]["jsonata"]
i = h.find("var FORN=[],FO_LINHAS=[]")
j = h.find("async function importarFornecedores")
print("===== 8784 front: aba Fornecedores (trecho)")
print(h[i:i + 5600])
print("\n--- importarFornecedores ---")
print(h[j:j + 1500])
k = h.find('id="fo_')
print("\n--- HTML da aba (primeiros ids fo_) ---")
m = re.search(r'<section[^>]*id="v_fornecedores".{0,2600}', h, re.S) or re.search(r'.{300}id="fo_busca".{0,1800}', h, re.S)
print(m.group(0)[:2800] if m else "nao achei")
