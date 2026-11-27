"""IAG-31: amplia a Table 000005 (Config_Alcada_RC) adicionando Campo58
('Aprovador Indicado Obrigatorio - Ativo', S/N) -- chave de config
liga/desliga da etapa, pedida pela spec.

Segue o MESMO padrao seguro ja validado com sucesso em _iag42_add_col.py
(IAG-42, Table 3): le o schema atual completo, salva backup, adiciona 1
coluna PRESERVANDO as 36 existentes + TPerms + TTableCMaestro, reenvia via
PUT /TablesCMaestro. Idempotente: se Campo58 ja existir, nao faz nada.

Risco: edicao de schema de tabela EXISTENTE (nao criacao de tabela nova).
Mitigado por: (1) mesmo padrao usado com sucesso na IAG-42 sem incidentes,
diferente da operacao que causou o INCIDENTE-000003 (que foi uma edicao
diferente, nao uma simples adicao de coluna no final); (2) backup do schema
completo antes de qualquer mudanca; (3) preserva 100% das colunas e
permissoes existentes, so adiciona 1 coluna nova no final.

Uso: python _iag31_p4_add_coluna_config.py [--apply]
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

j = get_schema(5)
cols = j.get("TColunas", [])
tt = j.get("TTableCMaestro", {})
perms = j.get("TPerms", [])
print("Titulo=%s colunas=%d perms=%d" % (tt.get("Titulo"), len(cols), len(perms)))

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-31-SCHEMA5-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
json.dump(j, open(os.path.join(bkdir, "schema-000005.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("BACKUP", os.path.join(bkdir, "schema-000005.json"))

nomes = [c.get("name") for c in cols]
if "Campo58" in nomes:
    print("Campo58 JA existe -- nada a fazer.")
    raise SystemExit(0)

nova = {"name": "Campo58", "type": "text", "label": "Aprovador Indicado Obrigatorio - Ativo",
        "description": "S/N -- liga/desliga a exigencia de aprovador indicado na abertura da RC (IAG-31)",
        "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"}
novas_cols = cols + [nova]

dados = {"TTableCMaestro": tt, "TPerms": perms, "TColunas": novas_cols}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"

if not APPLY:
    print("DRY-RUN: schema montado com %d colunas (36+1). Rode com --apply para gravar." % len(novas_cols))
    raise SystemExit(0)

r = urllib.request.Request(HOST_API + "/TablesCMaestro", data=body.encode(),
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
with urllib.request.urlopen(r, context=CTX, timeout=40) as resp:
    out = resp.read().decode("utf-8", errors="replace")
print("PUT resp:", out[:200])

j2 = get_schema(5)
nomes2 = [c.get("name") for c in j2.get("TColunas", [])]
print("VERIFICACAO: colunas=%d Campo58_presente=%s" % (len(nomes2), "Campo58" in nomes2))
