import json, urllib.request, ssl, sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
CTX = ssl.create_default_context()
TOK = login()
def lst(tid, q=""):
    req = urllib.request.Request("https://api.desk.ms/TablesMaestro%d/lista" % tid, data=json.dumps({"Pesquisa": q, "Ativo": "1"}).encode(), headers={"Authorization": TOK, "Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")).get("root") or []
total = 0
for tid in (26, 7, 6, 11, 10, 21, 9):
    rows = lst(tid, "[TESTE REG]")
    hit = [r for r in rows if any("[TESTE REG]" in str(v) for v in r.values())]
    # tambem procurar chaves de evento residuais do B3
    extra = []
    if tid in (21, 10):
        for q in ("REG176", "REG177", "APROVSEL:RFQ-REG", "SELECAO:RFQ-REG", "RESULTADO:RFQ-REG"):
            for r in lst(tid, q):
                if any(("REG176" in str(v) or "REG177" in str(v)) for v in r.values()):
                    extra.append(r)
    n = len(hit) + len(extra)
    total += n
    print("Table %2d: [TESTE REG]=%d, extra_B3=%d" % (tid, len(hit), len(extra)))
# faixas de alcada devem estar restauradas (vazias originalmente)
print("TOTAL residuo:", total)
