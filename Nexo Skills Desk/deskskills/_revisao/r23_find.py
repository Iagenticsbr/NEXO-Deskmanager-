# -*- coding: utf-8 -*-
"""R23 (SO LEITURA): trecho do 8238 que exige 'solicitante ativo com o mesmo e-mail do operador'."""
import sys, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
d, f, _ = dd.pull("8238")
for b in f["config"]:
    j = b.get("jsonata") or ""
    for m in re.finditer(r"N.o existe um solicitante|def build_miniapp_form|Solicitantes|/Usuarios", j):
        print("=====", b["name"], m.group(0), m.start())
    i = j.find("def build_miniapp_form")
    if i >= 0:
        print(j[i:i + 7000])
