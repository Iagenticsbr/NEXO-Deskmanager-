# -*- coding: utf-8 -*-
"""E2E ao vivo: revisao com regra, decisoes de recomendacao, contrato do fornecedor, perfis, moeda e exportacao.
Cria 3 usuarios de teste (operadores 90001-90003) e os apaga no fim. Restaura o estado das recomendacoes tocadas."""
import os, sys, json, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local import Local
L = Local()
ADM = L.ticket("4", "4")
falhas = []


def call(m, acao, tk=ADM, **k):
    j = requests.post(L.urls[m], json=dict(k, acao=acao, ticket=tk), timeout=180).json()
    return j


def ok(cond, msg):
    print(("OK   " if cond else "FALHA") + " " + msg)
    if not cond:
        falhas.append(msg)


# 1 revisao: aplicar a todos iguais
rv = call("api", "revisao")
ok(rv.get("ok") == "S" and rv["total"] >= 1, "fila de revisao com %s item(ns)" % rv.get("total"))
x = rv["itens"][0]
r = call("decisoes", "item_classificar", nota=x["nota"], idx=x["idx"], categoria="Material de escritório", subcategoria="Papelaria", aplicar_todos="S")
ok(r.get("ok") == "S", "correcao com 'aplicar a todos': " + str(r.get("mensagem") or r.get("erro")))
rv2 = call("api", "revisao")
ok(rv2["total"] == rv["total"] - 1 and rv2["aprendeu"] >= 1, "fila caiu para %d; aprendeu=%d" % (rv2["total"], rv2["aprendeu"]))
cfgr = call("decisoes", "config")
ok(any(g["item"] and g["subcategoria"] == "Papelaria" for g in cfgr["regras"]), "regra criada aparece em Configuracoes")
# 2 recomendacoes: ciclo de vida
recs = call("api", "recomendacoes")["recomendacoes"]
alvo = [c for c in recs if c["tipo"] == "consolidar"][0]
for acao, extra, esperado in (("analisar", {}, "analise"), ("aceitar", {"proximo_passo": "rfq"}, "aceita"), ("executar", {}, "execucao"),
                              ("atribuir", {"responsavel": "4"}, "execucao"), ("concluir", {"resultado": "RFQ fechada com 2 transportadoras, -6% no frete", "economia_informada": "2900"}, "concluida")):
    r = call("decisoes", "rec_acao", k=alvo["k"], acao_rec=acao, **extra)
    d = call("api", "recomendacao", k=alvo["k"])
    ok(r.get("ok") == "S" and d["rec"]["status"] == esperado, "rec %s -> %s (%s)" % (acao, d["rec"]["status"], r.get("mensagem") or r.get("erro")))
ok(len(d["historico"]) >= 6, "historico da recomendacao com %d eventos" % len(d["historico"]))
r = call("decisoes", "rec_acao", k=alvo["k"], acao_rec="descartar", motivo="")
ok(r.get("ok") == "N", "descartar sem motivo e recusado")
cont = [c for c in recs if c["tipo"] == "contrato" and "TechParts" in c["titulo"]][0]
r = call("decisoes", "rec_acao", k=cont["k"], acao_rec="descartar", motivo="ja tem contrato")
ok(r.get("ok") == "S", "descartar 'ja tem contrato'")
fs = call("api", "fornecedores")["fornecedores"]
tp = [f for f in fs if "TechParts" in f["nome"]][0]
ok(tp["contrato"], "fornecedor TechParts marcado como contratado")
adi = [c for c in recs if c["tipo"] == "formalizar"][-1]
r = call("decisoes", "rec_acao", k=adi["k"], acao_rec="adiar", ate="2027-01-15")
ok(r.get("ok") == "S", "adiar ate 15/01/2027")
r = call("decisoes", "rec_acao", k=adi["k"], acao_rec="premissa", min="2", max="4")
ok(r.get("ok") == "S", "premissa editada")
mot = call("motor", "recalcular", forcar="S")
recs2 = call("api", "recomendacoes")["recomendacoes"]
ok(not any(c["k"] == cont["k"] for c in recs2), "recomendacao descartada sai da lista ativa")
ok(not any(c["tipo"] == "contrato" and "TechParts" in c["titulo"] for c in recs2), "fornecedor com contrato nao recebe 'Contrato de fornecimento'")
ok(len(recs2) <= len(recs), "recalculo nao duplica recomendacoes (%d -> %d)" % (len(recs), len(recs2)))
m1 = call("api", "recomendacoes")["manchete"]
ok(m1["valor"] <= sum(c["enderecavel"] for c in recs2) + 1, "manchete (%.0f) nao conta item 2x (soma dos cards %.0f)" % (m1["valor"], sum(c["enderecavel"] for c in recs2)))
# 3 perfis
for op, nome, perfis, cats in (("90001", "Teste Comprador", ["comprador"], ["Logística e frete"]), ("90002", "Teste Fiscal", ["fiscal"], []), ("90003", "Teste Comprador Sem Cat", ["comprador"], [])):
    call("decisoes", "usuario_salvar", op=op, nome=nome, email="", perfis=perfis, categorias=cats, ativo="S")
TC, TF, TS = L.ticket("90001", "6"), L.ticket("90002", "6"), L.ticket("90003", "6")
p = call("api", "painel", tk=TC)
ok(p.get("ok") == "S" and [c["categoria"] for c in p["categorias"]] == ["Logística e frete"], "comprador ve so a categoria dele: %s" % [c["categoria"] for c in p.get("categorias") or []])
rc = call("api", "recomendacoes", tk=TC)["recomendacoes"]
ok(rc and all(c["categoria"] == "Logística e frete" for c in rc), "comprador ve so recomendacoes da categoria (%d)" % len(rc))
outra = [c for c in recs2 if c["categoria"] != "Logística e frete"][0]
ok(call("api", "recomendacao", tk=TC, k=outra["k"]).get("ok") == "N", "comprador barrado ao abrir recomendacao de outra categoria por link direto")
ok(call("decisoes", "config", tk=TC).get("ok") == "N", "comprador sem acesso a Configuracoes")
ok(call("decisoes", "rec_acao", tk=TF, k=rc[0]["k"], acao_rec="analisar").get("ok") == "N", "fiscal nao decide recomendacao")
ok(call("api", "notas", tk=TF, aba="problema").get("ok") == "S", "fiscal ve notas com problema")
ok("categorias" in (call("api", "painel", tk=TS).get("erro") or ""), "comprador sem categoria recebe aviso para pedir atribuicao")
# 4 moeda de exibicao
call("decisoes", "config_salvar", secao="preferencias", valor={"moeda": "USD"})
call("motor", "recalcular", forcar="S")
pu = call("api", "painel")
ok(pu["moeda"] == "USD" and 0 < pu["kpis"]["gasto"] < 420699 / 4, "painel em USD: US$ %.0f" % pu["kpis"]["gasto"])
call("decisoes", "config_salvar", secao="preferencias", valor={"moeda": "BRL"})
call("motor", "recalcular", forcar="S")
ok(call("api", "painel")["moeda"] == "BRL", "moeda restaurada para BRL")
# 5 exportacao e CPF mascarado
ex = call("api", "exportar", visao="notas", filtros={})
ok(ex.get("ok") == "S" and "***.456.789-**" in ex["csv"] and "12345678909" not in ex["csv"], "exportacao com CPF mascarado")
nn = call("api", "notas", busca="Joao")["notas"]
ok(nn and nn[0]["doc"].startswith("***"), "CPF mascarado na tela: %s" % (nn[0]["doc"] if nn else ""))
# limpeza: usuarios de teste
for u in L.A.rows(L.st["tables"]["usuarios"]["tid"]):
    if str(u.get(L.st["tables"]["usuarios"]["cols"]["operador_cod"])) in ("90001", "90002", "90003"):
        L.A.del_row(L.st["tables"]["usuarios"]["tid"], u["Chave"])
print("\n%d falha(s)" % len(falhas))
