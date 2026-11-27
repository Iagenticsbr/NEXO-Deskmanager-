"""IAG-42: amplia a Table 000003 (Nexo_RFQ_Compras) adicionando Campo54
(label 'Config Snapshot (JSON)') para o snapshot da config por RFQ.

Le o schema atual, salva backup, adiciona 1 coluna preservando as 28 + TPerms +
TTableCMaestro, reenvia via PUT /TablesCMaestro, e verifica relendo o schema.
Idempotente: se Campo54 ja existir, nao faz nada. Uso: python _iag42_add_col.py [--apply]
"""
import json, urllib.parse, datetime, os, sys, urllib.request, ssl
from _dm_conn import login, _req, HOST_API

APPLY = "--apply" in sys.argv
t = login()
CTX = ssl.create_default_context()

def get_schema(chave):
    body = "Chave=%s&OrigemID=&App=Panel" % str(chave).zfill(6)
    return json.loads(_req(HOST_API + "/TablesCMaestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"},
        method="POST"))

j = get_schema(3)
cols = j.get("TColunas", [])
tt = j.get("TTableCMaestro", {})
perms = j.get("TPerms", [])
print("Titulo=%s colunas=%d perms=%d" % (tt.get("Titulo"), len(cols), len(perms)))

# backup do schema
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-42-TABLE3-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(j, open(os.path.join(bkdir, "schema-000003.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("BACKUP", os.path.join(bkdir, "schema-000003.json"))

nomes = [c.get("name") for c in cols]
if "Campo54" in nomes:
    print("Campo54 JA existe — nada a fazer."); raise SystemExit(0)

nova = {"name": "Campo54", "type": "text", "label": "Config Snapshot (JSON)",
        "description": "Snapshot da config de RFQ (prazos/pesos/SMTP/templates) no momento da abertura — IAG-42",
        "grid": "N", "import": "S", "export": "S", "required": "N", "Ex": "0"}
novas_cols = cols + [nova]

dados = {"TTableCMaestro": tt, "TPerms": perms, "TColunas": novas_cols}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"

if not APPLY:
    print("DRY-RUN: schema montado com %d colunas (28+1). Rode com --apply para gravar." % len(novas_cols))
    raise SystemExit(0)

r = urllib.request.Request(HOST_API + "/TablesCMaestro", data=body.encode(),
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
with urllib.request.urlopen(r, context=CTX, timeout=40) as resp:
    out = resp.read().decode("utf-8", errors="replace")
print("PUT resp:", out[:200])

# verificar
j2 = get_schema(3)
nomes2 = [c.get("name") for c in j2.get("TColunas", [])]
print("VERIFICACAO: colunas=%d Campo54_presente=%s" % (len(nomes2), "Campo54" in nomes2))
