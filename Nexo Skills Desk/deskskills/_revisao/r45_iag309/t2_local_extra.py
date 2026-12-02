# -*- coding: utf-8 -*-
# Casos da IAG-309 anexados ao fim da suite local da IAG-307 (t2_local.py gera o arquivo combinado).
# Usa DB, run, sign, ok, seed, put, REQ, COMP, MST, OUT do t2_local da R44.
import datetime as _dt, time as _tm

_real_time = _tm.time


def _em(data_br, hora=12):
    """epoch para uma data/hora do Brasil (UTC-3)."""
    d = _dt.datetime.strptime(data_br, "%Y-%m-%d") + _dt.timedelta(hours=hora + 3)
    return (d - _dt.datetime(1970, 1, 1)).total_seconds()


def _com_hoje(data_br, fn):
    _tm.time = lambda: _em(data_br)
    try:
        return fn()
    finally:
        _tm.time = _real_time


def _sol_ev(rfq):
    return sorted([x for x in DB[21].values() if x["Campo27"] == "ParecerSolicitado" and x["Campo26"] == "PARECER:" + rfq], key=lambda x: x["Chave"])[-1]


print("\n--- IAG-309 ---")
# os casos mexem no relogio (ate +10 dias): sessoes de teste com validade longa
REQ, COMP = sign("req@x.com", "Req Um", ttl=40 * 86400), sign("comp@x.com", "Comp", ttl=40 * 86400)
seed()
put("x/TablesMaestro26", json={"TTableMaestro": {"Campo26": "RC-P-01", "Campo27": "RFQ-P-01", "Campo28": "Teclado", "Campo33": "Aprovado", "Campo34": "Req Um", "Campo38": "TI e Tecnologia", "Campo52": "req@x.com"}})
put("x/TablesMaestro1", json={"TTableMaestro": {"Campo26": "RC-P-01", "Campo51": "req@x.com"}})
put("x/TablesMaestro7", json={"TTableMaestro": {"Campo26": "RFQ-P-01", "Campo28": "Forn P", "Campo34": "10", "Campo33": "Enviada"}})

r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
ok("consultar sem parecer devolve prazo_padrao 3", r["ok"] == "S" and r["_d"].get("prazo_padrao") == 3 and r["_d"].get("existe") is False, r["_d"])
# sexta 04/12/2026 + 1 dia util = segunda 07/12
r = _com_hoje("2026-12-04", lambda: run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "prazo_dias": "1", "ctx": COMP}))
ok("sexta + 1 dia util vence na segunda", r["ok"] == "S" and r["_d"].get("vence_em") == "2026-12-07", r["_d"])
ev = _sol_ev("RFQ-T-01")
ok("ParecerSolicitado grava prazo_dias e vence_em", json.loads(ev["Campo31"]).get("prazo_dias") == 1 and json.loads(ev["Campo31"]).get("vence_em") == "2026-12-07")
r = _com_hoje("2026-12-07", lambda: run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP}))
ok("no dia do vencimento: nao atrasado", r["_d"].get("atrasado") is False and r["_d"].get("vence_em") == "2026-12-07", r["_d"])
r = _com_hoje("2026-12-09", lambda: run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP}))
ok("dois dias uteis depois: atrasado 2", r["_d"].get("atrasado") is True and r["_d"].get("dias_atraso") == 2, r["_d"])
r = _com_hoje("2026-12-09", lambda: run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ}))
ok("abrir do requisitante traz vence_em e atrasado", r["_d"]["parecer"].get("vence_em") == "2026-12-07" and r["_d"]["parecer"].get("atrasado") is True)
r = _com_hoje("2026-12-09", lambda: run({"op": "listar", "ctx": REQ}))
ok("listar traz vence_em e atrasado", r["_d"]["pareceres"][0].get("vence_em") == "2026-12-07" and r["_d"]["pareceres"][0].get("atrasado") is True, r["_d"]["pareceres"][0])
for v, nome in (("-1", "negativo"), ("31", "acima de 30"), ("abc", "texto")):
    r = run({"op": "solicitar", "chaveRFQ": "RFQ-P-01", "prazo_dias": v, "ctx": COMP})
    ok("prazo %s recusado" % nome, r["ok"] == "N" and "prazo" in r["erro"].lower(), r["erro"])
r = _com_hoje("2026-12-03", lambda: run({"op": "solicitar", "chaveRFQ": "RFQ-P-01", "prazo_dias": "0", "ctx": COMP}))
ok("prazo 0 vence hoje", r["ok"] == "S" and r["_d"].get("vence_em") == "2026-12-03", r["_d"])
# padrao vindo da configuracao (CFG:parecer_prazo_dias = 5): quinta 03/12 + 5 uteis = quinta 10/12
put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "CFG:parecer_prazo_dias", "Campo27": "ConfigNexo", "Campo29": "2026-12-01 10:00:00", "Campo31": json.dumps({"valor": 5})}})
r = _com_hoje("2026-12-03", lambda: run({"op": "consultar", "chaveRFQ": "RFQ-S-01", "ctx": COMP}))
ok("prazo_padrao lido da configuracao (5)", r["_d"].get("prazo_padrao") == 5, r["_d"])
r = _com_hoje("2026-12-03", lambda: run({"op": "devolver", "chaveRFQ": "RFQ-P-01", "ctx": REQ, "resultado": "aprovado"}))
put("x/TablesMaestro7", json={"TTableMaestro": {"Campo26": "RFQ-S-01", "Campo28": "Forn S", "Campo34": "10", "Campo33": "Enviada"}})
r = _com_hoje("2026-12-03", lambda: run({"op": "solicitar", "chaveRFQ": "RFQ-S-01", "ctx": COMP}))
ok("sem prazo no pedido usa o padrao: 03/12 + 5 uteis = 10/12", r["ok"] == "S" and r["_d"].get("vence_em") == "2026-12-10" and r["_d"].get("prazo_dias") == 5, r["_d"])
# pedido antigo (sem vence_em): data do pedido + padrao
ev = _sol_ev("RFQ-S-01")
dd = json.loads(ev["Campo31"]); dd.pop("vence_em", None); dd.pop("prazo_dias", None)
ev["Campo31"] = json.dumps(dd); ev["Campo29"] = _dt.datetime.fromtimestamp(_em("2026-12-01")).strftime("%Y-%m-%d %H:%M:%S")
r = _com_hoje("2026-12-03", lambda: run({"op": "consultar", "chaveRFQ": "RFQ-S-01", "ctx": COMP}))
ok("pedido antigo: 01/12 + 5 uteis = 08/12", r["_d"].get("vence_em") == "2026-12-08", r["_d"].get("vence_em"))
# linha do tempo com lembrete e dois ciclos
put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "PARECER:RFQ-T-01", "Campo27": "ParecerLembrete", "Campo28": "Rotina 08:00", "Campo29": "2026-12-08 11:00:00",
                                                 "Campo31": json.dumps({"ciclo": 1, "data": "2026-12-08", "vence_em": "2026-12-07", "dias_atraso": 1, "via": "simulado"})}})
r = _com_hoje("2026-12-09", lambda: run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP}))
ok("lembretes do ciclo contados", r["_d"].get("lembretes") == 1, r["_d"].get("lembretes"))
r = _com_hoje("2026-12-09", lambda: run({"op": "devolver", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "resultado": "reprovado", "geral": "Nao atende"}))
# o carimbo do evento usa o relogio real: coloca a devolucao em 09/12 (depois do vencimento 07/12)
for _x in DB[21].values():
    if _x["Campo27"] == "ParecerDevolvido" and _x["Campo26"] == "PARECER:RFQ-T-01":
        _x["Campo29"] = _dt.datetime.fromtimestamp(_em("2026-12-09")).strftime("%Y-%m-%d %H:%M:%S")
r = _com_hoje("2026-12-09", lambda: run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "prazo_dias": "2", "ctx": COMP}))
for _x in DB[21].values():
    if _x["Campo27"] == "ParecerSolicitado" and json.loads(_x["Campo31"]).get("ciclo") == 2:
        _x["Campo29"] = _dt.datetime.fromtimestamp(_em("2026-12-09", 13)).strftime("%Y-%m-%d %H:%M:%S")
r = _com_hoje("2026-12-09", lambda: run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP}))
tl = r["_d"].get("linha_do_tempo") or []
tipos = sorted(x["tipo"] for x in tl)
ok("linha do tempo: 2 pedidos, 1 lembrete, 1 devolvido", tipos == ["devolvido", "lembrete", "pedido", "pedido"], tipos)
dv = [x for x in tl if x["tipo"] == "devolvido"][0]
ok("devolucao depois do vencimento marcada fora do prazo", dv.get("no_prazo") is False, dv)
ok("ciclo novo: lembretes zerados e prazo novo (09/12 + 2 = 11/12)", r["_d"].get("lembretes") == 0 and r["_d"].get("vence_em") == "2026-12-11" and r["_d"].get("ciclo") == 2, r["_d"])
r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("requisitante continua sem acesso ao consultar de Compras", r["ok"] == "N")
# SMTP: colunas corretas da Table 4 (Campo27 host, Campo28 senha, Campo29 usuario, Campo30 remetente, Campo1 porta)
DB.setdefault(4, {}).clear()
put("x/TablesMaestro4", json={"TTableMaestro": {"Campo26": "RC_SMTP", "Campo27": "smtp.x", "Campo28": "senha-secreta", "Campo29": "u@x.com", "Campo30": "Compras", "Campo1": "587"}})
_vistos = []
class _SMTP2:
    def __init__(s, host, porta, timeout=None):
        _vistos.append((host, porta))
    def starttls(s): pass
    def login(s, u, p): _vistos.append(("login", u, p))
    def sendmail(s, f, t, m): _vistos.append(("de", f, t))
    def quit(s): pass
smtplib.SMTP = _SMTP2
r = run({"op": "solicitar", "chaveRFQ": "RFQ-P-01", "ctx": COMP})
ok("SMTP usa host/porta/usuario/senha das colunas certas", r["_d"].get("notificacao") == "email" and ("smtp.x", 587) in _vistos and ("login", "u@x.com", "senha-secreta") in _vistos and ("de", "u@x.com", ["req@x.com"]) in _vistos, (_vistos, r["_d"]))
smtplib.SMTP = FakeSMTP
