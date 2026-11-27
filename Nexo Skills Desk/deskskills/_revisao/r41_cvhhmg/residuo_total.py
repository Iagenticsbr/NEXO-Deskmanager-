# -*- coding: utf-8 -*-
"""Varredura de residuo dos testes no cvhhmg: 28 tables do Nexo + Clientes/Usuarios de fornecedor de teste.
Com --limpar, apaga SO o que for claramente de teste (E2E / [TESTE REG] / DBG / @teste.local)."""
import sys, json, re, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
LIMPAR = "--limpar" in sys.argv
LOG = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))
C = Amb("cvhhmg"); C.login(); H = {"Authorization": C.tok, "Content-Type": "application/json"}
MARCA = re.compile(r"E2E|\[TESTE REG\]|RC-DBG|PAC-DBG|RFQ-DBG|teste\.local|Gestor DBG")
tot = 0
for n in sorted({int(v) for v in LOG["mapa"]["tables"].values()} | {8}):
    try:
        rows = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=60).json().get("root") or []
    except Exception as e:
        print("T%d erro leitura %s" % (n, str(e)[:60])); continue
    hit = [x for x in rows if MARCA.search(json.dumps(x, ensure_ascii=False))]
    if hit:
        tot += len(hit); print("T%d residuo %d:" % (n, len(hit)), [(x.get("Chave"), x.get("Campo26")) for x in hit][:6])
        if LIMPAR:
            for x in hit:
                requests.delete("https://api.desk.ms/TablesMaestro%d" % n, headers=H, json={"Chave": str(x["Chave"])}, timeout=60)
print("tables: residuo total", tot)
for path, col in (("/Clientes/lista", {"Chave": "on", "NomeFantasia": "on", "RazaoSocial": "on", "Email": "on"}),
                  ("/Usuarios/lista", {"Chave": "on", "Nome": "on", "Email": "on", "Cliente": "on"})):
    for q in ("TESTE REG", "teste.local", "E2E"):
        r = requests.post("https://api.desk.ms" + path, headers=H, json={"Pesquisa": q, "Ativo": "", "Colunas": col, "Ordem": []}, timeout=60).json()
        hit = [x for x in (r.get("root") or []) if MARCA.search(json.dumps(x, ensure_ascii=False))]
        for x in hit:
            print(path, q, "->", x.get("Chave"), x.get("NomeFantasia") or x.get("Nome"), x.get("Email"), x.get("Cliente"))
