# -*- coding: utf-8 -*-
"""Roda o PARSE_Dashboards (original e novo) localmente com dados ficticios.

Nao acessa o Desk: requests.post e trocado por um falso que devolve linhas
sinteticas das Tables 1, 26, 6, 7, 11 e 21. Confere que:
- o novo nao quebra (ok = S) com e sem filtros e em todos os periodos;
- os KPIs antigos continuam iguais aos do original;
- o bloco "gestor" vem preenchido.
Tambem grava novo/dados_exemplo.json para o preview local da tela.
uso: python teste_backend.py
"""
import os, sys, json, types, datetime, random, base64, hmac, hashlib, time

AQUI = os.path.dirname(os.path.abspath(__file__))
random.seed(7)
agora = datetime.datetime.now()
SEC = "segredo-de-teste"


def d(dias):
    return (agora - datetime.timedelta(days=dias)).strftime("%Y-%m-%d %H:%M:%S")


CATS = ["TI", "Manutencao", "Escritorio", "Servicos", "Logistica"]
COMPS = ["Ana Compras", "Bruno Compras", "Carla Compras"]
FORN = ["Fornecedor %s" % c for c in "ABCDEFGH"]
ST_RC = ["Aprovado"] * 6 + ["Aguardando aprovacao", "Reprovado", "aberto"]
T = {1: [], 26: [], 6: [], 7: [], 11: [], 21: []}
for i in range(140):
    idade = random.randint(0, 420)
    cat = random.choice(CATS)
    rc = "RC-%04d" % i
    st = random.choice(ST_RC)
    val = round(random.uniform(500, 40000), 2)
    T[1].append({"Chave": i, "Campo26": rc, "Campo27": "Item %d" % i, "Campo30": str(val), "Campo31": "CC-%d" % (i % 4),
                 "Campo32": "solic%d@x.com" % (i % 9), "Campo33": st, "Campo34": d(idade), "Campo37": cat, "Campo42": "gestor@x.com"})
    if st != "Aprovado":
        continue
    rfq = "RFQ-%04d" % i
    final = random.random() < 0.7
    T[26].append({"Chave": i, "Campo26": rc, "Campo27": rfq, "Campo28": "Item %d" % i, "Campo29": "1", "Campo31": str(val),
                  "Campo33": "Concluido" if final else "Em cotacao", "Campo35": d(max(idade - 1, 0)), "Campo38": cat,
                  "Campo53": random.choice(COMPS)})
    n = random.randint(1, 4)
    for k in range(n):
        T[6].append({"Campo26": rfq, "Campo34": "Respondido"})
        orig = val * random.uniform(0.95, 1.1)
        T[7].append({"Campo26": rfq, "Campo33": "Vencedora" if (final and k == 0) else "Enviada",
                     "Campo34": str(round(orig, 2)), "Campo35": str(round(orig * random.uniform(0.85, 1.0), 2))})
    if final:
        T[11].append({"Campo26": "OC-%04d" % i, "Campo27": rfq, "Campo28": rc, "Campo29": "Item %d" % i,
                      "Campo31": random.choice(FORN), "Campo35": random.choice(["Enviada", "Enviada", "Erro ERP"]),
                      "Campo36": "gestor@x.com", "Campo37": d(max(idade - random.randint(2, 20), 0)), "Campo41": str(val * 0.93)})
T[11].append({"Campo26": "OC-AVULSA", "Campo27": "", "Campo28": "", "Campo31": "Fornecedor Z", "Campo35": "Enviada",
              "Campo37": d(10), "Campo41": "1500"})


class Resp:
    def __init__(self, rows):
        self._r = rows

    def json(self):
        return {"root": self._r, "total": str(len(self._r))}


def fake_post(url, headers=None, json=None, timeout=None):
    tid = int(url.split("TablesMaestro")[1].split("/")[0])
    return Resp(T.get(tid, []))


fake_requests = types.ModuleType("requests")
fake_requests.post = fake_post
sys.modules["requests"] = fake_requests


def sign(email):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": "Teste", "x": int(time.time()) + 600}).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SEC.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def rodar(arq, **params):
    code = open(arq, encoding="utf-8").read()
    assert code.startswith("#python")
    b = {"acao": "Dashboards", "ctx": sign("master@x.com")}
    b.update(params)
    mem = {"BEGIN_init": b, "PARSE_Authorization": {"Authorization": "x"},
           "PARSE_ConfigNX": {"nx_secret": SEC, "nx_masters": "master@x.com"}}
    g = {"memoria": mem}
    exec(compile(code, arq, "exec"), g)
    r = g["resultado"]
    assert r.get("ok") == "S", r
    return json.loads(r["dados_json"])


orig = os.path.join(AQUI, "live", "PARSE_Dashboards.txt")
novo = os.path.join(AQUI, "novo", "PARSE_Dashboards.txt")
for dias in (30, 90, 365, 0):
    a = rodar(orig, dias=dias)
    n = rodar(novo, dias=dias)
    assert a["kpis"] == n["kpis"], ("kpis mudaram", dias, a["kpis"], n["kpis"])
    for k in ("uso_por_area", "uso_por_usuario", "saving", "negociacoes"):
        assert a[k] == n[k], (k, dias)
    g = n["gestor"]
    assert len(g["mensal"]) == 12 and g["equipe"] and "valor_oc" in g["atual"]
    assert (g["anterior"] is None) == (dias == 0)
    fq = [e["qtd"] for e in n["estrategico"]["funil"]]
    assert fq == sorted(fq, reverse=True), ("funil nao diminui", dias, fq)
    assert fq[0] == n["kpis"]["rcs_total"], ("funil deve partir das RCs do periodo", fq)
    print("dias=%-3d ok | atual=%s" % (dias, {k: g["atual"][k] for k in ("valor_oc", "saving_pct", "sla_pct", "ciclo_dias", "backlog_atrasado")}))

f1 = rodar(novo, dias=365, categoria="TI")
assert set(x["categoria"] for x in f1["estrategico"]["spend_por_categoria"]) <= {"TI"}
f2 = rodar(novo, dias=365, comprador="Ana Compras")
assert [e["comprador"] for e in f2["gestor"]["equipe"]] == ["Ana Compras"]
print("filtros ok | TI ocs:", f1["gestor"]["atual"]["ocs"], "| Ana rfqs:", f2["gestor"]["atual"]["rfqs"])

# periodo personalizado (de/ate inclusivos)
de = (agora - datetime.timedelta(days=40)).strftime("%Y-%m-%d")
ate = (agora - datetime.timedelta(days=12)).strftime("%Y-%m-%d")
c = rodar(novo, dias=90, de=de, ate=ate)
fimx = datetime.datetime.strptime(ate, "%Y-%m-%d") + datetime.timedelta(days=1)
inix = datetime.datetime.strptime(de, "%Y-%m-%d")
esperado = sum(1 for r in T[1] if inix <= datetime.datetime.strptime(r["Campo34"], "%Y-%m-%d %H:%M:%S") < fimx)
gp = c["gestor"]["periodo"]
assert c["kpis"]["rcs_total"] == esperado, (c["kpis"]["rcs_total"], esperado)
assert gp["personalizado"] == "S" and gp["ini"] == de and gp["fim"] == ate, gp
assert c["gestor"]["anterior"] is not None and c["periodo_dias"] == (fimx - inix).days
assert rodar(novo, dias=90, de=ate, ate=de)["kpis"]["rcs_total"] == esperado  # datas invertidas
assert rodar(novo, dias=90, de="lixo", ate="")["kpis"] == rodar(novo, dias=90)["kpis"]  # sem datas validas = igual a antes
print("periodo personalizado ok | %s a %s: %d RCs" % (de, ate, esperado))
h_or, h_nv = os.path.join(AQUI, "live", "PARSE_Historicos.txt"), os.path.join(AQUI, "novo", "PARSE_Historicos.txt")
for dd in (30, 90, 0):
    a, n = rodar(h_or, dias=dd), rodar(h_nv, dias=dd)
    a.pop("gerado_em", None); n.pop("gerado_em", None)
    assert a == n, ("Historicos mudou sem datas", dd)
hp = rodar(h_nv, dias=90, de=de, ate=ate)
print("historicos ok | personalizado chaves:", sorted(hp.keys())[:8])

ex = rodar(novo, dias=90)
json.dump(ex, open(os.path.join(AQUI, "novo", "dados_exemplo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("pendencias:", ex["gestor"]["pendencias_total"], "| equipe:", len(ex["gestor"]["equipe"]))
print("TUDO OK")
