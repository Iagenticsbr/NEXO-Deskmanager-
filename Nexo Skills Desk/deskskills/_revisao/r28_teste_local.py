# -*- coding: utf-8 -*-
"""R28: teste LOCAL do backend da pesquisa (bloco real do 8784 montado como no deploy) e da acao 'satisfacao' do agente,
contra uma Table 21 falsa em memoria. Nao fala com a Desk.
Uso: python r28_teste_local.py [iagentics|hmg]"""
import sys, json, datetime
from r28_fake import Desk, CC, Agente, ctx, perfil_row
AMB = sys.argv[1] if len(sys.argv) > 1 else "iagentics"
falhas = []
def ok(c, t):
    print(("  OK    " if c else "  FALHA ") + t)
    if not c:
        falhas.append(t)
def pj(r):
    return json.loads(r.get("pesquisa_json") or "{}")

SOL, COMP, MAS = "sol@cliente.com", "comp@cliente.com", "master@cliente.com"
desk = Desk([perfil_row(COMP, ["comprador"]), perfil_row(MAS, ["master"]),
             {"Chave": "9", "Campo26": "SATISF:x@x.com", "Campo27": "PesquisaSatisfacao", "Campo28": "[TESTE REG] x", "Campo29": "2026-10-10 10:00:00", "Campo30": "2026-T4",
              "Campo31": json.dumps({"geral": 1, "navegacao": 1, "nps": 0, "modulos": {}})}])
cc = CC(desk, AMB)
print("== guard (sessao)")
ok(cc({"acao": "PesquisaSatisfacao", "op": "estado"}).get("ok") == "N", "sem ctx = negado")
ok(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(SOL, seg="z" * 48)}).get("ok") == "N", "assinatura forjada = negada")
r = cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(SOL, exp=1000)}); ok(r.get("ok") == "N" and "expirada" in r.get("erro", ""), "sessao expirada = negada")
ok(not desk.puts, "nenhuma gravacao nas negativas")

print("== solicitante")
r = cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(SOL, "Ana Souza")}); e = pj(r)
ok(r.get("ok") == "S" and e.get("mostrar") == "S" and e.get("motivo") == "pendente", "estado inicial: mostrar")
ok([m["id"] for m in e["modulos"]] == ["rc", "minhas", "mia"], "modulos do solicitante: %s" % [m["id"] for m in e["modulos"]])
ok(e.get("nome") == "Ana", "primeiro nome para a saudacao")
r = cc({"acao": "PesquisaSatisfacao", "op": "responder", "ctx": ctx(SOL), "respostas": {"navegacao": 4}})
ok(r.get("ok") == "N" and not desk.puts, "sem nota geral = erro e nada gravado")
r = cc({"acao": "PesquisaSatisfacao", "op": "responder", "ctx": ctx(SOL), "respostas": {"geral": 9, "navegacao": 4}})
ok(r.get("ok") == "N", "nota fora de 1..5 = erro")
r = cc({"acao": "PesquisaSatisfacao", "op": "responder", "ctx": ctx(SOL, "Ana Souza"), "respostas": {"geral": 4, "navegacao": 5, "velocidade": "3", "nps": 9,
        "modulos": {"rc": 4, "minhas": 0, "torre": 1, "mia": 7}, "comentario": "<script>alert(1)</script> Gostei do formulario"}})
ok(r.get("ok") == "S" and len(desk.puts) == 1, "resposta gravada (1 registro)")
g = desk.puts[-1]; d = json.loads(g["Campo31"])
ok(g["Campo26"] == "SATISF:" + SOL and g["Campo27"] == "PesquisaSatisfacao" and g["Campo30"].startswith(str(datetime.date.today().year) + "-T"), "chave/tipo/ciclo: %s %s %s" % (g["Campo26"], g["Campo27"], g["Campo30"]))
ok(d["modulos"] == {"rc": 4, "minhas": 0}, "so modulos do perfil e notas validas: %s" % d["modulos"])
ok("<" not in d["comentario"] and d["velocidade"] == 3 and d["nps"] == 9 and d["perfis"] == ["solicitante"], "comentario sem < >, velocidade/nps/perfis: %r" % d)
e = pj(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(SOL)}))
ok(e.get("mostrar") == "N" and e.get("motivo") == "respondida_neste_ciclo", "depois de responder nao mostra no mesmo trimestre")
for x in desk.t21:
    if x.get("Campo26") == "SATISF:" + SOL:
        x["Campo30"] = "2020-T1"
e = pj(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(SOL)}))
ok(e.get("mostrar") == "S", "no trimestre seguinte volta a aparecer")

print("== comprador: adiar e nao mostrar novamente")
e = pj(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(COMP)}))
ok([m["id"] for m in e["modulos"]] == ["rc", "minhas", "mia", "alc", "rfq", "spend"], "modulos do comprador")
ok(cc({"acao": "PesquisaSatisfacao", "op": "adiar", "ctx": ctx(COMP), "tela": "home"}).get("ok") == "S", "adiar grava")
e = pj(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(COMP)})); ok(e.get("mostrar") == "N" and e.get("motivo") == "adiada", "adiada por 24 h")
desk.t21[-1]["Campo29"] = (datetime.datetime.now() - datetime.timedelta(hours=25)).strftime("%Y-%m-%d %H:%M:%S")
e = pj(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(COMP)})); ok(e.get("mostrar") == "S", "depois de 24 h volta")
ok(cc({"acao": "PesquisaSatisfacao", "op": "dispensar", "ctx": ctx(COMP)}).get("ok") == "S", "'nao mostrar novamente' grava a flag")
f = desk.puts[-1]; ok(f["Campo27"] == "PesquisaSatisfacaoFlag" and json.loads(f["Campo31"])["tipo"] == "nunca", "flag tipo nunca")
for x in desk.t21:
    if x.get("Campo26") == "SATISF:" + COMP:
        x["Campo30"] = "2020-T1"; x["Campo29"] = "2020-01-01 10:00:00"
e = pj(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(COMP)})); ok(e.get("mostrar") == "N" and e.get("motivo") == "nao_mostrar_novamente", "flag vale para sempre (outros trimestres)")
r = cc({"acao": "PesquisaSatisfacao", "op": "apagar", "ctx": ctx(COMP)}); ok(r.get("ok") == "N", "operacao desconhecida = erro")

print("== master")
e = pj(cc({"acao": "PesquisaSatisfacao", "op": "estado", "ctx": ctx(MAS, "Ronaldo")})); ok(len(e["modulos"]) == 9, "master avalia os 9 modulos")
cc({"acao": "PesquisaSatisfacao", "op": "responder", "ctx": ctx(MAS, "Ronaldo"), "respostas": {"geral": 2, "navegacao": 2, "nps": 5, "modulos": {"rc": 2, "torre": 3, "adm": 1}, "comentario": "Menu confuso"}})
ok(all(p["Campo26"].startswith("SATISF:") and p["Campo27"].startswith("PesquisaSatisfacao") for p in desk.puts), "so grava registros da pesquisa na T21 (%d)" % len(desk.puts))

print("== agente: acao satisfacao")
for x in desk.t21:
    if x.get("Campo26") == "SATISF:" + SOL:
        x["Campo30"] = "2026-T4"; x["Campo29"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
ag = Agente(desk)
ok(ag("satisfacao", {"dias": 90}, "errado" * 8).get("ok") == "N", "assinatura errada = negada")
s = ag("satisfacao", {"dias": 90})
print("   ", {k: s.get(k) for k in ("respostas_total", "respondentes", "media_geral", "media_navegacao", "nps", "promotores", "detratores", "nao_mostrar_novamente", "adiamentos")})
ok(s.get("ok") == "S" and s["respostas_total"] == 2, "2 respostas (teste [TESTE REG] ignorado)")
ok(s["media_geral"] == 3.0 and s["media_navegacao"] == 3.5 and s["nps"] == 0 and s["promotores"] == 1 and s["detratores"] == 1, "medias e NPS")
ok(s["modulos"]["rc"]["media"] == 3.0 and s["modulos"]["minhas"]["nao_uso"] == 1 and s["modulos"]["adm"]["media"] == 1.0, "por modulo: %s" % {k: (v["media"], v["n"], v["nao_uso"]) for k, v in s["modulos"].items()})
ok(s["nao_mostrar_novamente"] == 1, "conta quem pediu 'nao mostrar novamente'")
ok(any(r["comentario"] == "Menu confuso" for r in s["respostas"]), "comentarios devolvidos")
ok(ag("info", {}).get("versao_agente") == "1.2", "versao 1.2")
u = Agente(Desk([x for x in desk.t21 if str(x.get("Campo27")).startswith("PesquisaSatisfacao")]))("uso", {"dias": 30})
ok(u.get("ok") == "S" and sum(sum(v.values()) for v in u["modulos"].values()) == 0 and not u["usuarios_ativos"], "'uso' nao conta as respostas da pesquisa")
print("FALHAS:", len(falhas), falhas)
sys.exit(1 if falhas else 0)
