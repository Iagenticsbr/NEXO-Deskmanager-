"""Reverte a Table 000003 ao schema do backup (28 colunas originais), para
restaurar o acesso direto que ficou bloqueado apos a ampliacao.
Uso: python _iag42_revert_col.py [--apply]
"""
import json, glob, urllib.parse, urllib.request, ssl, sys
from _dm_conn import login, _req, HOST_API

APPLY = "--apply" in sys.argv
t = login()
CTX = ssl.create_default_context()

bk = json.load(open(sorted(glob.glob("backups/IAG-42-TABLE3-*/schema-000003.json"))[0], encoding="utf-8"))
tt = bk["TTableCMaestro"]; perms = bk["TPerms"]; cols = bk["TColunas"]
print("Backup: %d colunas, titulo=%s" % (len(cols), tt.get("Titulo")))

dados = {"TTableCMaestro": tt, "TPerms": perms, "TColunas": cols}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"

if not APPLY:
    print("DRY-RUN: reverteria para %d colunas. Rode com --apply." % len(cols)); raise SystemExit(0)

r = urllib.request.Request(HOST_API + "/TablesCMaestro", data=body.encode(),
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
with urllib.request.urlopen(r, context=CTX, timeout=40) as resp:
    print("PUT resp:", resp.read().decode()[:150])

# verificar acesso restaurado
def lista(tid):
    b = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    return _req(HOST_API + "/TablesMaestro%d/lista" % tid, data=b,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST")
out = lista(3)
d = json.loads(out)
if "erro" in d:
    print("AINDA BLOQUEADO:", out[:120])
else:
    print("ACESSO RESTAURADO: n=%d RFQs" % len(d.get("root", [])))
