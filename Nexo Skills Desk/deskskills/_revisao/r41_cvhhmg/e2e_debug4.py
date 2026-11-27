# -*- coding: utf-8 -*-
"""Diagnostico: SalvarPerfil / pendencias do gestor / convite 8451 no cvhhmg. Limpa o que criar."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_cvhhmg_ctx import E, ctx, TOKEN
ADM = ctx["FRAMES"]["adm"]; S = ctx["SECRET"]; mctx = E._sign(S, ctx["MASTER"], "Ronaldo Bueno")
EM = "e2e.dbg.gestor@teste.local"; NM = "Gestor DBG E2E"
def P(nome, url, body):
    try:
        r = E._post(url, body); print(nome, "->", json.dumps(r, ensure_ascii=False)[:500]); return r
    except Exception as e:
        print(nome, "EXC", type(e).__name__, str(e)[:300]); return {}
P("SalvarPerfil", ADM, {"acao": "SalvarPerfil", "email": EM, "nome": NM, "chave_operador": "", "perfis": ["gestor"], "ctx": mctx})
time.sleep(2)
rows = [x for x in E._lst(TOKEN, 21, "PERFIL:" + EM) if str(x.get("Campo26")) == "PERFIL:" + EM]
print("linhas PERFIL na T21->26:", [(x.get("Chave"), x.get("Campo27"), x.get("Campo31")) for x in rows])
P("ListarPerfis", ADM, {"acao": "ListarPerfis", "ctx": mctx})
gctx = E._sign(S, EM, NM)
P("HomePerfil gestor", ADM, {"acao": "HomePerfil", "ctx": gctx})
P("ListarPendencias", ADM, {"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": NM, "ctx": gctx})
r = P("Convidar", ctx["SOURCING8451"], {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "", "nome": "[TESTE REG] Forn DBG",
        "email": "e2e.forn.dbg@teste.local", "motivo": "dbg [TESTE REG]", "chaveRFQ": "RFQ-DBG-01", "chaveRC": "RC-DBG-01", "item": "[TESTE REG] x", "qtd": "1"})
# limpeza
P("SalvarPerfil off", ADM, {"acao": "SalvarPerfil", "email": EM, "nome": NM, "chave_operador": "", "perfis": ["gestor"], "ativo": "N", "ctx": mctx})
for x in [x for x in E._lst(TOKEN, 21, "PERFIL:" + EM) if str(x.get("Campo26")) == "PERFIL:" + EM]:
    E._tbl(TOKEN, "TablesMaestro21", {"Chave": str(x.get("Chave"))}, "DELETE")
for tid in (6, 10, 21):
    for x in E._lst(TOKEN, tid, "DBG"):
        if "DBG" in json.dumps(x, ensure_ascii=False):
            E._tbl(TOKEN, "TablesMaestro%d" % tid, {"Chave": str(x.get("Chave"))}, "DELETE"); print("limpou", tid, x.get("Chave"))
if isinstance(r, dict):
    print("cliente/usuario criados:", r.get("chaveCliente"), r.get("chaveSolicitante"))
