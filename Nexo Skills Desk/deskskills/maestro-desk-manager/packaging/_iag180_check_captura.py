"""Verifica se a resposta ao e-mail de teste (Reply-To -> TokenEmail do 8495)
foi capturada: lista os registros recentes da Timeline (Table 000010) e procura
qualquer coisa recente relacionada. Nao expoe segredos.
"""
import json, urllib.parse
from _dm_conn import login, _req, HOST_API

t = login()
def lista(tid, q=""):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": q, "Ativo": "1"})) + "&App=Panel"
    return json.loads(_req(HOST_API + "/TablesMaestro%d/lista" % tid, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST"))

# Timeline 000010: Campo30 = timestamp, Campo29 = tipo evento, Campo31 = detalhe
rows = lista(10).get("root", [])
out = []
out.append("TIMELINE (000010) total=%d - ultimos por data:" % len(rows))
def key(r): return str(r.get("Campo30", ""))
for r in sorted(rows, key=key, reverse=True)[:15]:
    out.append("  Chave=%s | %s | tipo=%s | rfq=%s | %s" % (
        r.get("Chave"), r.get("Campo30"), r.get("Campo29"), r.get("Campo26"),
        str(r.get("Campo31", ""))[:80]))
open("_cap_out.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
