# -*- coding: utf-8 -*-
"""Amostra campos reais das tabelas usadas pelo dashboard. Grava em utf-8."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post

TOKEN = login()
TABLES = [1, 26, 6, 7, 11, 10, 21]

def rows(tid):
    out = api_post(TOKEN, "/TablesMaestro%d/lista" % tid, {"Pesquisa": "", "Ativo": "1"},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host="https://api.desk.ms")
    try:
        return (json.loads(out).get("root") or [])
    except Exception as e:
        return [{"__erro__": str(e)[:100]}]

buf = []
for tid in TABLES:
    r = rows(tid)
    buf.append("==== Table %d: %d linhas ====" % (tid, len(r)))
    if r:
        # mostra ate 3 amostras com campos nao-vazios
        for sample in r[:3]:
            campos = {k: v for k, v in sample.items() if k.startswith("Campo") and str(v).strip() != ""}
            buf.append("  CHAVE=%s campos: %s" % (sample.get("Chave"), json.dumps(campos, ensure_ascii=False)))
        # distribuicao de campos preenchidos
        preenchidos = {}
        for x in r:
            for k, v in x.items():
                if k.startswith("Campo") and str(v).strip() != "":
                    preenchidos[k] = preenchidos.get(k, 0) + 1
        buf.append("  campos preenchidos (campo:count): %s" % json.dumps(dict(sorted(preenchidos.items(), key=lambda kv: int(kv[0][5:]))), ensure_ascii=False))
    buf.append("")

open(r"C:\Users\Bueno\Documents\deskskills\_revisao\probe_tables_out.txt", "w", encoding="utf-8").write("\n".join(buf))
print("OK, escrito probe_tables_out.txt")
