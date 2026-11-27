"""Extrai o Fluxo vivo do 8238 para arquivos separados, para analise segura
(sem alterar nada). Grava cada bloco jsonata e cada constante em _fase_extract/.
"""
import json, os, urllib.parse, base64
from _dm_conn import login, api_post, HOST_ENV

token = login()
raw = api_post(token, "/Maestro", {"Chave": "8238"},
               extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])

outdir = "_8238_live"
os.makedirs(outdir, exist_ok=True)

# salvar o fluxo inteiro
json.dump(fluxo, open(os.path.join(outdir, "_fluxo_full.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# salvar cada bloco
idx = []
for b in fluxo.get("config", []):
    name = b.get("name", "sem_nome")
    js = b.get("jsonata") or ""
    fn = os.path.join(outdir, "BLOCO_%s.txt" % name)
    open(fn, "w", encoding="utf-8").write(js)
    idx.append("BLOCO %-30s %d chars" % (name, len(js)))

# salvar cada constante
for c in fluxo.get("constants", []):
    k = c.get("key", "sem_key")
    v = str(c.get("value", ""))
    fn = os.path.join(outdir, "CONST_%s.txt" % k)
    open(fn, "w", encoding="utf-8").write(v)
    idx.append("CONST %-30s %d chars" % (k, len(v)))

open(os.path.join(outdir, "_index.txt"), "w", encoding="utf-8").write("\n".join(idx))
print("\n".join(idx))
