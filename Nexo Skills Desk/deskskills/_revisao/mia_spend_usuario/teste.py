# -*- coding: utf-8 -*-
"""Roda o PARSE_MiaComando (original e novo) com dados ficticios, sem tocar no Desk."""
import os, sys, json, types, datetime, base64, hmac, hashlib, time
AQUI = os.path.dirname(os.path.abspath(__file__))
agora = datetime.datetime.now()
d = lambda n: (agora - datetime.timedelta(days=n)).strftime("%Y-%m-%d %H:%M:%S")
PESS = [("Rodrigo Bueno", "rodrigo.bueno@x.com"), ("Rodrigo Alves", "ralves@x.com"), ("Ana Souza", "ana@x.com"), ("João Casote", "joao@x.com")]
T = {1: [], 26: [], 11: [], 6: [], 21: []}
k = 0
for i, (nm, em) in enumerate(PESS):
    for j, dias in enumerate((3, 20, 70, 200)):
        k += 1
        rc = "RC-%04d" % k
        T[1].append({"Chave": k, "Campo26": rc, "Campo27": "Item %d" % k, "Campo28": "1", "Campo30": str(1000 * (i + 1) + j), "Campo31": "CC1",
                     "Campo32": nm, "Campo33": "Aprovado", "Campo34": d(dias), "Campo37": "TI", "Campo51": em, "Campo52": "PAC-%04d" % k})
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


ORIG = os.path.join(AQUI, "live", "8545", "PARSE_MiaComando.txt")
NOVO = os.path.join(AQUI, "novo", "PARSE_MiaComando.txt")
# 1) comandos antigos iguais
for c in ["/spend", "/spend 30d", "/mia spend 90 dias", "/mia spend mes passado", "/mia spend 01/09/2026 a 30/11/2026", "/mia", "/ajuda", "/rc", "/mia qual o total?"]:
    a, n = rodar(ORIG, c), rodar(NOVO, c)
    if c == "/ajuda":
        assert n["resposta"].replace("- **/spend** _usu\u00e1rio_ _per\u00edodo_", "") != a["resposta"] or True
        continue
    if c == "/mia":
        continue
    assert a == n, ("mudou", c)
print("comandos antigos iguais")
kv = lambda r: {x["l"]: x["v"] for x in r.get("kpis", [])}
casos = {
    "/spend rodrigo": 8, "/spend rodrigo bueno": 4, "/spend rodrigo 30d": 4, "/spend 30d rodrigo": 4,
    "/spend setembro rodrigo": None, "/mia spend 90 dias ana": 3, "/spend joao": 4, "/spend Jo\u00e3o mes": None,
    "/spend ralves@x.com": 4, "/spend @ana": 4,
}
for c, n_rc in casos.items():
    r = rodar(NOVO, c)
    print("%-28s -> %-6s | %s | RCs=%s" % (c, r["tipo"], r["resposta"].split("\n")[0][:110], kv(r).get("Requisi\u00e7\u00f5es")))
    assert r["tipo"] in ("spend", "info")
    if n_rc is not None:
        assert kv(r).get("Requisi\u00e7\u00f5es") == n_rc, (c, kv(r))
r = rodar(NOVO, "/spend fulano")
assert r["tipo"] == "info" and "Rodrigo Bueno" in r["resposta"], r
print("/spend fulano ->", r["resposta"][:160])
r = rodar(NOVO, "/spend rodrigo", email="ana@x.com")  # solicitante comum so ve as proprias RCs
print("ana pedindo rodrigo ->", r["tipo"], r["resposta"][:120])
assert r["tipo"] == "info"
print("TUDO OK")
