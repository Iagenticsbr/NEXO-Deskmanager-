# -*- coding: utf-8 -*-
"""IAG-321 filtros do /spend: roda o PARSE_MiaComando (publicado e novo) com dados ficticios, sem tocar no Desk."""
import os, sys, json, types, datetime, base64, hmac, hashlib, time
AQUI = os.path.dirname(os.path.abspath(__file__))
agora = datetime.datetime.now()
d = lambda n: (agora - datetime.timedelta(days=n)).strftime("%Y-%m-%d %H:%M:%S")
PESS = [("Rodrigo Bueno", "rodrigo.bueno@iagenticsbr.com"), ("Rodrigo Alves", "ralves@iagenticsbr.com"), ("Ana Souza", "ana@iagenticsbr.com"), ("João Casote", "joao@iagenticsbr.com")]
T = {1: [], 26: [], 11: [], 6: [], 21: []}
k = 0
for i, (nm, em) in enumerate(PESS):
    for j, dias in enumerate((3, 20, 70, 200)):
        k += 1
        rc = "RC-%04d" % k
        T[1].append({"Chave": k, "Campo26": rc, "Campo27": "Item %d" % k, "Campo28": "1", "Campo30": str(1000 * (i + 1) + j), "Campo31": ["1001 - TI", "Financeiro", "Compras Corporativas", "Facilities"][j],
                     "Campo32": nm, "Campo33": "Aprovado", "Campo34": d(dias), "Campo37": ["TI-HARDWARE", "Facilities e Infraestrutura", "Marketing e Eventos", "TI e Tecnologia"][i], "Campo51": em, "Campo52": "PAC-%04d" % k})
        T[26].append({"Campo26": rc, "Campo27": "RFQ-%04d-01" % k, "Campo33": "Concluido"})
        T[11].append({"Campo26": "OC-%04d" % k, "Campo27": "RFQ-%04d-01" % k, "Campo28": rc, "Campo31": "Fornecedor %d" % i, "Campo35": "Enviada", "Campo37": d(max(dias - 1, 0)), "Campo41": str(900 * (i + 1))})


class R:
    def __init__(s, r): s.r = r
    def json(s): return {"root": s.r, "total": str(len(s.r))}


def fake_post(url, headers=None, json=None, timeout=None):
    try:
        tid = int(url.split("TablesMaestro")[1].split("/")[0])
    except Exception:
        return R([])
    return R(T.get(tid, []))


fr = types.ModuleType("requests"); fr.post = fake_post; fr.get = fake_post
sys.modules["requests"] = fr
SEC = "s"


def ctx(email):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": "Teste", "x": int(time.time()) + 600}).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SEC.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def rodar(arq, comando, email="master@x.com"):
    code = open(arq, encoding="utf-8").read()
    mem = {"BEGIN_init": {"comando": comando, "ctx": ctx(email)}, "PARSE_Authorization": {"Authorization": "x"},
           "PARSE_Config28": {"nx_secret": SEC, "nx_masters": "master@x.com"}}
    g = {"memoria": mem}
    exec(compile(code, arq, "exec"), g)
    r = g["resultado"]
    assert r.get("ok") == "S", r
    return json.loads(r["cmd_json"])



ORIG = os.path.join(AQUI, "live2", "8545", "PARSE_MiaComando.txt")
NOVO = os.path.join(AQUI, "novo2", "PARSE_MiaComando.txt")
for c in ["/spend 30d", "/spend tudo", "/mia spend 90 dias", "/mia spend mes passado", "/mia spend 01/09/2026 a 30/11/2026", "/rc", "/mia qual o total?",
          "/spend rodrigo", "/spend rodrigo 30d", "/spend setembro rodrigo", "/spend ralves@iagenticsbr.com", "/spend @ana"]:
    assert rodar(ORIG, c) == rodar(NOVO, c), ("mudou", c)
print("comandos antigos iguais")
kv = lambda r: {x["l"]: x["v"] for x in r.get("kpis", [])}
def ver(c, tipo, n_rc=None, email="master@x.com"):
    r = rodar(NOVO, c, email)
    print("%-34s -> %-8s | %s" % (c, r["tipo"], r["resposta"].split("\n")[0][:120]))
    for it in r.get("itens", [])[:6]:
        print("      [%s] %s -> %s" % (it["titulo"], it["texto"], it["perg"]))
    assert r["tipo"] == tipo, r
    if n_rc is not None:
        assert kv(r).get("Requisi\u00e7\u00f5es") == n_rc, (c, kv(r))
    return r
r = ver("/spend", "insights"); assert [i["perg"] for i in r["itens"]] == ["/spend tudo", "/spend periodo", "/spend usuario", "/spend area", "/spend categoria"]
ver("/mia spend", "insights"); ver("/gasto", "insights") if False else None
r = ver("/spend periodo", "insights"); assert len(r["itens"]) == 6
r = ver("/spend usuario", "insights"); assert len(r["itens"]) == 4
r = ver("/spend area", "insights"); assert len(r["itens"]) == 4
r = ver("/spend área 30d", "insights"); assert len(r["itens"]) == 2
r = ver("/spend solicitante mes", "insights")
for it in rodar(NOVO, "/spend area")["itens"] + rodar(NOVO, "/spend usuario")["itens"] + rodar(NOVO, "/spend categoria 90d")["itens"]:   # todo cartao tem que funcionar
    rr = rodar(NOVO, it["perg"]); assert rr["tipo"] == "spend", (it, rr)
ver('/spend area "1001 - TI"', "spend", 4)
ver('/spend area "1001 - TI" 90d', "spend", 4)
ver("/spend area ti", "spend", 4)
ver("/spend area financeiro 30d", "spend", 4)
ver("/spend area compras", "spend", 4)
ver("/spend centro de custo facilities", "spend", 4)
ver("/spend ano area facilities", "spend")
ver("/mia spend area TI", "spend", 4)
ver("/spend usuario rodrigo bueno", "spend", 4)
ver('/spend usuario "Ana Souza" 90d', "spend", 3)
r = ver("/spend area marketing", "info"); assert "Financeiro" in r["resposta"]
ver("/spend area", "insights", email="ana@iagenticsbr.com")
r = rodar(NOVO, "/ajuda"); assert "/spend area" in r["resposta"]
print("TUDO OK")

r = ver("/spend categoria", "insights"); assert len(r["itens"]) == 4
r = ver("/spend ti", "spend", 4); assert r.get("area") == "1001 - TI", r.get("area")
r = ver("/spend ti 30d", "spend"); assert r.get("area") == "1001 - TI"
r = ver("/spend categoria hardware", "spend", 4); assert r.get("categoria") == "TI-HARDWARE"
r = ver("/spend categoria ti", "spend", 8)
r = ver("/spend marketing", "spend", 4); assert r.get("categoria") == "Marketing e Eventos"
r = ver("/spend facilities", "spend", 4); assert r.get("area") == "Facilities"
r = ver("/spend rodrigo", "spend", 8); assert "solicitante" in r
r = ver("/spend zzz", "info"); assert "Rodrigo Bueno" in r["resposta"] and "Financeiro" in r["resposta"] and "TI-HARDWARE" in r["resposta"]
r = ver("/spend area zzz", "info"); assert "Financeiro" in r["resposta"] and "Rodrigo" not in r["resposta"]
r = ver("/spend @iagenticsbr", "spend", 16)
print("TUDO OK 2")
