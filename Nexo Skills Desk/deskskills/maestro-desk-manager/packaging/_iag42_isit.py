import json, urllib.parse
from _dm_conn import login, _req, HOST_API, HOST_ENV, api_post

t = login()
out = []

# 1) Existe um MAESTRO com chave 000003 ou 3? (para descartar confusao tabela x maestro)
try:
    r = api_post(t, "/Maestro", {"Chave": "0003"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(r)
    nome = d.get("TMaestro", {}).get("Nome")
    out.append("Maestro chave 0003 -> Nome=%r (se None/vazio, nao e' maestro)" % nome)
except Exception as e:
    out.append("Maestro 0003 -> erro/nao existe: %s" % str(e)[:80])

# 2) A tabela 000003 existe na LISTA de TablesCMaestro (definicoes)?
def lista_defs():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1", "Ordem": []})) + "&App=Panel&Mobile=false"
    return json.loads(_req(HOST_ENV + "/TablesCMaestro/lista", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST"))
defs = lista_defs().get("root", [])
achou = [x for x in defs if str(x.get("Chave")) == "000003"]
out.append("\nTabela 000003 na lista de definicoes? %s" % ("SIM" if achou else "NAO"))
if achou:
    out.append("  registro def: %s" % json.dumps(achou[0], ensure_ascii=False))

# 3) Comparar os campos da definicao de 000003 (sumida) vs 000001 (visivel) na LISTA
d1 = [x for x in defs if str(x.get("Chave")) == "000001"]
if d1 and achou:
    a, b = d1[0], achou[0]
    out.append("\n=== campos da LISTA def: T1(visivel) vs T3(sumida) ===")
    for k in sorted(set(a) | set(b)):
        mark = "  <<<" if a.get(k) != b.get(k) else ""
        out.append("  %-16s T1=%r | T3=%r%s" % (k, a.get(k), b.get(k), mark))

# 4) A tabela 000003 tem dados? (contagem via lista de dados)
open("_iag42_isit.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
