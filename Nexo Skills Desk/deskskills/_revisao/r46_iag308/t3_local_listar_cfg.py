# -*- coding: utf-8 -*-
"""R46 / IAG-308 - teste local, contra API simulada, do PARSE_Listar (8531) e dos blocos de Regras de cotacao (8534)
com os patches da IAG-308 aplicados sobre o codigo vivo."""
import json, sys, types
from _base import live
import listar_8531, cfg_8534

RES = []


def ok(nome, cond, det=""):
    RES.append((nome, bool(cond)))
    print(("[PASS] " if cond else "[FAIL] ") + nome + ((" -> " + str(det)[:220]) if det else ""))


class Resp:
    def __init__(self, obj, code=200):
        self.status_code, self._o, self.text = code, obj, json.dumps(obj)

    def json(self):
        return self._o


DB, SEQ, PUTS = {}, [9000], []


def _tab(url):
    return int(url.split("TablesMaestro")[1].split("/")[0])


def post(url, headers=None, json=None, timeout=None):
    if url.endswith("/lista"):
        q = str((json or {}).get("Pesquisa") or "")
        rows = [dict(r) for r in DB.get(_tab(url), {}).values()]
        if q:
            rows = [r for r in rows if any(q in str(v) for v in r.values())]
        return Resp({"root": rows})
    return Resp({})


def put(url, headers=None, json=None, timeout=None):
    row = dict(json["TTableMaestro"])
    t = DB.setdefault(_tab(url), {})
    if not row.get("Chave"):
        SEQ[0] += 1
        row["Chave"] = SEQ[0]
    t[int(row["Chave"])] = row
    PUTS.append((_tab(url), row))
    return Resp({"Chave": row["Chave"]})


fake = types.ModuleType("requests")
fake.post, fake.put = post, put
sys.modules["requests"] = fake
runner = getattr(__builtins__, "exec", None) or __builtins__["exec"]


def roda(src, begin, extra=None):
    mem = {"BEGIN_init": begin, "PARSE_Authorization": {"Authorization": "tok"}, "PARSE_ConfigNX": {"nx_secret": "", "nx_masters": ""}}
    mem.update(extra or {})
    g = {"memoria": mem}
    runner(compile(src, "bloco", "exec"), g)
    return g["resultado"]


def ins(tid, row):
    put("x/TablesMaestro%d" % tid, json={"TTableMaestro": row})


# ---------------------------------------------------------------- Listar
LST = listar_8531.patch(live("8531", "PARSE_Listar"))
for p in ("{{", "exec(", "eval(", "getattr(", "importlib"):
    ok("Listar sem '%s'" % p, p not in LST)
LST.encode("cp1252")
for code, st in (("RFQ-A-01", "Aprovado"), ("RFQ-B-01", "Aprovado"), ("RFQ-C-01", "Cotacao Aprovada"), ("RFQ-D-01", "Aprovado"), ("RFQ-E-01", "Aprovado")):
    ins(26, {"Campo26": code.replace("RFQ", "RC"), "Campo27": code, "Campo28": "Item " + code, "Campo33": st, "Campo35": "2026-12-01 10:00:00"})
    ins(6, {"Campo26": code, "Campo34": "Respondido"})
    ins(7, {"Campo26": code, "Campo28": "Forn", "Campo33": "Enviada", "Campo34": "10"})
ins(21, {"Campo26": "PARECER:RFQ-A-01", "Campo27": "ParecerSolicitado", "Campo29": "2026-12-01 11:00:00", "Campo31": json.dumps({"ciclo": 1, "vence_em": "2026-12-04"})})
ins(21, {"Campo26": "PARECER:RFQ-B-01", "Campo27": "ParecerSolicitado", "Campo29": "2026-12-01 11:00:00", "Campo31": json.dumps({"ciclo": 1, "vence_em": "2026-12-04"})})
ins(21, {"Campo26": "PARECER:RFQ-B-01", "Campo27": "ParecerDevolvido", "Campo29": "2026-12-02 11:00:00", "Campo31": json.dumps({"ciclo": 1, "resultado": "aprovado"})})
ins(21, {"Campo26": "PARECER:RFQ-C-01", "Campo27": "ParecerSolicitado", "Campo29": "2026-12-01 11:00:00", "Campo31": json.dumps({"ciclo": 1})})
ins(21, {"Campo26": "PARECER:RFQ-E-01", "Campo27": "ParecerSolicitado", "Campo29": "2026-12-01 11:00:00", "Campo31": json.dumps({"ciclo": 1})})
ins(21, {"Campo26": "PARECER:RFQ-E-01", "Campo27": "ParecerDevolvido", "Campo29": "2026-12-02 11:00:00", "Campo31": json.dumps({"ciclo": 1, "resultado": "reprovado"})})
ins(21, {"Campo26": "PARECER:RFQ-E-01", "Campo27": "ParecerSolicitado", "Campo29": "2026-12-03 11:00:00", "Campo31": json.dumps({"ciclo": 2, "vence_em": "2026-12-08"})})
ins(21, {"Campo26": "PARECER:RFQ-E-01", "Campo27": "ParecerLembrete", "Campo29": "2026-12-09 11:00:00", "Campo31": json.dumps({"ciclo": 2})})
r = roda(LST, {"acao": "Listar"})
ok("Listar ok", r.get("ok") == "S", r.get("erro"))
d = json.loads(r.get("dados_json") or "{}")
st = {q["rfq"]: q for q in d.get("rfqs", [])}
ok("pendente vira 'em revisao tecnica' com vencimento", st["RFQ-A-01"]["status_detalhado"] == "em revisao tecnica" and st["RFQ-A-01"]["parecer_vence_em"] == "2026-12-04" and st["RFQ-A-01"]["parecer_pendente"] == "S", st["RFQ-A-01"])
ok("devolvido volta ao status normal", st["RFQ-B-01"]["status_detalhado"] == "propostas preenchidas" and st["RFQ-B-01"]["parecer_pendente"] == "N", st["RFQ-B-01"]["status_detalhado"])
ok("cotacao aprovada nao muda", st["RFQ-C-01"]["status_detalhado"] == "em aprovacao", st["RFQ-C-01"]["status_detalhado"])
ok("sem parecer nao muda", st["RFQ-D-01"]["status_detalhado"] == "propostas preenchidas" and st["RFQ-D-01"]["parecer_pendente"] == "N")
ok("novo pedido apos devolucao volta a 'em revisao tecnica'", st["RFQ-E-01"]["status_detalhado"] == "em revisao tecnica" and st["RFQ-E-01"]["parecer_vence_em"] == "2026-12-08", st["RFQ-E-01"])
ok("KPIs: em revisao conta como aberta (5 abertas: em aprovacao tambem e aberta)", d["kpis"]["abertas"] == 5 and d["kpis"]["total"] == 5, d["kpis"])
ok("Listar nao grava nada", not PUTS[-1:] or PUTS[-1][1].get("Campo26") == "PARECER:RFQ-E-01")
DB[21] = {k: v for k, v in DB[21].items()}
DB[21][99999] = {"Chave": 99999, "Campo26": "PARECER:RFQ-D-01", "Campo27": "ParecerSolicitado", "Campo31": "nao-e-json"}
r = roda(LST, {"acao": "Listar"})
ok("evento com JSON quebrado nao derruba o Listar", r.get("ok") == "S", r.get("erro"))

# ---------------------------------------------------------------- Regras de cotacao (8534)
CAR = cfg_8534.patch_carregar(live("8534", "PARSE_Carregar_Config_RFQ"))
SAL = cfg_8534.patch_salvar(live("8534", "PARSE_Salvar_Config_RFQ"))
for nome, s in (("Carregar", CAR), ("Salvar", SAL)):
    for p in ("{{", "exec(", "eval(", "getattr("):
        ok("%s sem '%s'" % (nome, p), p not in s)
    s.encode("cp1252")
DB.pop(21, None)
del PUTS[:]
ins(8, {"Campo26": "RC_SMTP", "Campo1": "7", "Campo3": "50"})
r = roda(CAR, {"acao": "CarregarConfigRFQ"})
ok("Carregar sem regra devolve S", r.get("ok") == "S" and r.get("parecer_mostrar_precos") == "S", r)
n_antes = len(PUTS)
r = roda(SAL, {"acao": "SalvarConfigRFQ", "prazo_resposta": "9"})
ok("Salvar sem o campo nao grava regra na T21", r.get("ok") == "S" and not [p for p in PUTS[n_antes:] if p[0] == 21], PUTS[n_antes:])
ok("Salvar continua regravando a Table 8", any(p[0] == 8 and p[1].get("Campo1") == "9" for p in PUTS[n_antes:]))
r = roda(SAL, {"acao": "SalvarConfigRFQ", "prazo_resposta": "9", "parecer_mostrar_precos": "N"})
ev = [p[1] for p in PUTS if p[0] == 21]
ok("Salvar com N grava CFG:parecer_mostrar_precos ativo N", r.get("ok") == "S" and len(ev) == 1 and ev[0]["Campo26"] == "CFG:parecer_mostrar_precos" and json.loads(ev[0]["Campo31"]) == {"ativo": "N"} and ev[0]["Campo27"] == "ConfigNexo", ev)
r = roda(CAR, {"acao": "CarregarConfigRFQ"})
ok("Carregar le N", r.get("parecer_mostrar_precos") == "N", r.get("parecer_mostrar_precos"))
r = roda(SAL, {"acao": "SalvarConfigRFQ", "parecer_mostrar_precos": "N"})
ok("Salvar com o mesmo valor nao duplica evento", len([p for p in PUTS if p[0] == 21]) == 1)
for e in DB[21].values():
    e["Campo29"] = "2026-12-01 10:00:00"
r = roda(SAL, {"acao": "SalvarConfigRFQ", "parecer_mostrar_precos": "S"})
r = roda(CAR, {"acao": "CarregarConfigRFQ"})
ok("religar grava S e o Carregar le S", r.get("parecer_mostrar_precos") == "S" and len([p for p in PUTS if p[0] == 21]) == 2, r.get("parecer_mostrar_precos"))
falhas = [n for n, c in RES if not c]
print("\n%d/%d PASS" % (len(RES) - len(falhas), len(RES)))
sys.exit(1 if falhas else 0)
