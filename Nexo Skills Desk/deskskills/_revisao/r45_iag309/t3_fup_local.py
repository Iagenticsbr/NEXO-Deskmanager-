# -*- coding: utf-8 -*-
"""R45 / IAG-309 - teste local do PARSE_FUPAuto (8538) com o lembrete do parecer, contra uma API simulada.
Usa o codigo vivo puxado em r44_iag307/out/live/8538 + o patch de src/fup_8538.py."""
import datetime as dt, json, sys, time, types
from _base import live
import fup_8538

SRC = fup_8538.patch(live("8538", "PARSE_FUPAuto"))
RES = []


def ok(nome, cond, det=""):
    RES.append((nome, bool(cond)))
    print(("[PASS] " if cond else "[FAIL] ") + nome + ((" -> " + str(det)[:220]) if det else ""))


for p in ("{{", "exec(", "eval(", "importlib", "__import__", "subprocess", "statistics", "pickle", "marshal", "getattr(", "setattr(", "hasattr("):
    ok("codigo sem '%s'" % p, p not in SRC)
SRC.encode("cp1252")
compile(SRC, "PARSE_FUPAuto", "exec")
ok("compila e e cp1252", True)


class Resp:
    def __init__(self, obj, code=200):
        self.status_code, self._o, self.text = code, obj, json.dumps(obj)

    def json(self):
        return self._o


DB, SEQ, FUPS, MAILS = {}, [5000], [], []
LIXO = [False]


def _tab(url):
    return int(url.split("TablesMaestro")[1].split("/")[0])


def post(url, headers=None, json=None, timeout=None):
    if "lambda-url" in url:
        FUPS.append(json)
        return Resp({"success": "true"})
    if url.endswith("/lista"):
        t = _tab(url)
        if LIXO[0] and t == 21 and str(json.get("Pesquisa")) == "PARECER:":
            return Resp({"root": ["lixo"]})
        q = str(json.get("Pesquisa") or "")
        rows = [dict(r) for r in DB.get(t, {}).values()]
        if q:
            rows = [r for r in rows if any(q in str(v) for v in r.values())]
        return Resp({"root": rows})
    raise AssertionError("POST inesperado " + url)


def put(url, headers=None, json=None, timeout=None):
    row = dict(json["TTableMaestro"])
    t = DB.setdefault(_tab(url), {})
    if not row.get("Chave"):
        SEQ[0] += 1
        row["Chave"] = SEQ[0]
    t[int(row["Chave"])] = row
    return Resp({"Chave": row["Chave"]})


fake = types.ModuleType("requests")
fake.post, fake.put = post, put
sys.modules["requests"] = fake


class FakeSMTP:
    def __init__(self, host, porta, timeout=None):
        MAILS.append(("conecta", host, porta))

    def starttls(self):
        pass

    def login(self, u, p):
        MAILS.append(("login", u, p))

    def sendmail(self, f, t, m):
        MAILS.append(("envia", f, t))

    def quit(self):
        pass


import smtplib  # noqa: E402
smtplib.SMTP = FakeSMTP
_real = time.time


def em(data_br, hora=8):
    d = dt.datetime.strptime(data_br, "%Y-%m-%d") + dt.timedelta(hours=hora + 3)
    return (d - dt.datetime(1970, 1, 1)).total_seconds()


def run(hoje):
    time.time = lambda: em(hoje)
    try:
        g = {"memoria": {"BEGIN_init": {"acao": "FUPAutomatico"}, "PARSE_Authorization": {"Authorization": "tok"}}}
        runner = getattr(__builtins__, "exec", None) or __builtins__["exec"]
        runner(compile(SRC, "PARSE_FUPAuto", "exec"), g)
        return g["resultado"]
    finally:
        time.time = _real


def sol(rfq, solicitado_em, vence=None, prazo=None, ciclo=1, req="req@x.com", amb="iagenticshmg"):
    d = {"ciclo": ciclo, "rfq": rfq, "item": "Item " + rfq, "requisitante_email": req, "ambiente": amb}
    if vence:
        d["vence_em"] = vence
    if prazo is not None:
        d["prazo_dias"] = prazo
    put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "PARECER:" + rfq, "Campo27": "ParecerSolicitado", "Campo28": "Comp",
                                                     "Campo29": solicitado_em, "Campo31": json.dumps(d)}})


def lembretes(rfq=None):
    return [x for x in DB.get(21, {}).values() if x["Campo27"] == "ParecerLembrete" and (rfq is None or x["Campo26"] == "PARECER:" + rfq)]


# ---------------------------------------------------------------- cenario (hoje = quarta 09/12/2026)
sol("RFQ-VENCIDO", "2026-12-01 13:00:00", vence="2026-12-07", prazo=2)
sol("RFQ-HOJE", "2026-12-04 13:00:00", vence="2026-12-09", prazo=3)
sol("RFQ-FUTURO", "2026-12-08 13:00:00", vence="2026-12-14", prazo=4)
sol("RFQ-DEVOLVIDO", "2026-12-01 13:00:00", vence="2026-12-02", prazo=1)
put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "PARECER:RFQ-DEVOLVIDO", "Campo27": "ParecerDevolvido", "Campo29": "2026-12-02 15:00:00", "Campo31": json.dumps({"ciclo": 1, "resultado": "aprovado"})}})
sol("RFQ-ANTIGO", "2026-11-25 13:00:00")  # sem vence_em nem prazo: 25/11 + 3 uteis = 30/11
sol("RFQ-FECHADA", "2026-12-01 13:00:00", vence="2026-12-02", prazo=1)
put("x/TablesMaestro26", json={"TTableMaestro": {"Campo27": "RFQ-FECHADA", "Campo33": "Cotacao Aprovada"}})
# fornecedor convidado ha 5 dias (FUP dos fornecedores continua funcionando)
put("x/TablesMaestro6", json={"TTableMaestro": {"Campo26": "RFQ-X-01", "Campo34": "Convidado", "Campo36": "2026-11-20 10:00:00"}})  # o FUP usa o relogio real

r = run("2026-12-09")
print("resultado:", r)
ok("FUP dos fornecedores continua: 1 enviado", r.get("ok") == "S" and r.get("enviados") == "1" and len(FUPS) == 1, r)
L = {x["Campo26"][8:]: json.loads(x["Campo31"]) for x in lembretes()}
ok("vencido recebe lembrete com 2 dias uteis de atraso", L.get("RFQ-VENCIDO", {}).get("dias_atraso") == 2, L.get("RFQ-VENCIDO"))
ok("vence hoje recebe lembrete (0 de atraso)", L.get("RFQ-HOJE", {}).get("dias_atraso") == 0, L.get("RFQ-HOJE"))
ok("futuro NAO recebe", "RFQ-FUTURO" not in L)
ok("devolvido NAO recebe", "RFQ-DEVOLVIDO" not in L)
ok("pedido antigo sem prazo recebe (25/11 + 3 uteis = 30/11)", L.get("RFQ-ANTIGO", {}).get("vence_em") == "2026-11-30", L.get("RFQ-ANTIGO"))
ok("RFQ ja aprovada NAO recebe", "RFQ-FECHADA" not in L)
ok("sem SMTP: via simulado, data de hoje e ciclo 1", all(v.get("via") == "simulado" and v.get("data") == "2026-12-09" and v.get("ciclo") == 1 for v in L.values()), L)
ok("resultado informa 3 lembretes", str(r.get("pareceres_lembrados", "")).startswith("3 lembrete"), r.get("pareceres_lembrados"))
r = run("2026-12-09")
ok("segunda rodada no mesmo dia nao repete", len(lembretes()) == 3 and str(r.get("pareceres_lembrados")).startswith("0 lembrete"), r.get("pareceres_lembrados"))
r = run("2026-12-12")
ok("sabado: nenhum lembrete", len(lembretes()) == 3 and "fim de semana" in str(r.get("pareceres_lembrados")), r.get("pareceres_lembrados"))
put("x/TablesMaestro4", json={"TTableMaestro": {"Campo26": "RC_SMTP", "Campo27": "smtp.x", "Campo28": "senha", "Campo29": "u@x.com", "Campo30": "Compras", "Campo1": "2525"}})
r = run("2026-12-14")
L2 = [json.loads(x["Campo31"]) for x in lembretes() if json.loads(x["Campo31"]).get("data") == "2026-12-14"]
ok("segunda-feira seguinte: novo lembrete por e-mail (colunas certas da T4)", len(L2) == 4 and all(v["via"] == "email" for v in L2) and ("conecta", "smtp.x", 2525) in MAILS and ("login", "u@x.com", "senha") in MAILS, (len(L2), MAILS[:4]))
ok("e-mail vai ao requisitante", ("envia", "u@x.com", ["req@x.com"]) in MAILS)
LIXO[0] = True
r = run("2026-12-15")
ok("erro inesperado no lembrete nao derruba o FUP", r.get("ok") == "S" and str(r.get("pareceres_lembrados", "")).startswith("erro"), r)
LIXO[0] = False
falhas = [n for n, c in RES if not c]
print("\n%d/%d PASS" % (len(RES) - len(falhas), len(RES)))
sys.exit(1 if falhas else 0)
