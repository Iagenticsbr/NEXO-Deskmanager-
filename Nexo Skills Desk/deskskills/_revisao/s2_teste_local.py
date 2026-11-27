# -*- coding: utf-8 -*-
"""S2: teste do backend do Suporte rodando LOCALMENTE contra a API real do iagentics (cria 1 chamado [TESTE SUPORTE] e cancela no fim).
Uso: python s2_teste_local.py"""
import os, sys, json, time, hmac, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import s2_build as sb
from r28_env import amb
A = amb("iagentics"); st = sb.estado()
mg = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json"), encoding="utf-8"))
ag = json.load(open(os.path.join(AQUI, "r20_inv", "agentes.json"), encoding="utf-8"))
code = sb.suporte(mg["segredo"], mg["operadores"], mg["mgr_tid"], st["sup_tid"], "", st["autocats"])
F = []
def ok(c, t, extra=""):
    print(("OK   " if c else "FALHA ") + t + (("  " + str(extra)[:300]) if extra and not c else ""))
    if not c: F.append(t)
def rodar(begin):
    g = {"memoria": {"BEGIN_init": begin, "PARSE_Authorization": {"Authorization": A.tok}}}
    exec(code.split("\n", 1)[1], g)
    return g["resultado"]
def jd(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
def cli(ac, params, pre="iagenticshmg", seg=None, ts=None):
    ts = ts or str(int(time.time()))
    sig = hmac.new((seg or ag[pre]["segredo"]).encode(), ("sup|%s|%s|%s|%s" % (pre, ac, ts, jd(params))).encode("utf-8"), hashlib.sha256).hexdigest()
    return rodar({"cli": ac, "origem": pre, "ts": ts, "params": params, "sig": sig})
def tk(op="4"):
    m = "%s|%d" % (op, int(time.time()) + 3600)
    return m + "|" + hmac.new(mg["segredo"].encode(), m.encode(), hashlib.sha256).hexdigest()
def mgr(acao, **kw):
    kw.update({"acao": acao, "ticket": tk()}); return rodar(kw)
EM = "ronaldo.bueno@iagentics.com.br"
# negativas
ok(cli("abrir", {"email": EM}, seg="x" * 64).get("erro") == "Assinatura inválida.", "assinatura errada = negada")
ok("expirado" in str(cli("meus", {"email": EM}, ts=str(int(time.time()) - 900)).get("erro")), "pedido expirado = negado")
ok("negado" in str(rodar({"acao": "tk_lista"}).get("erro")).lower(), "Manager sem ticket = negado")
ok("permiss" in str(rodar({"acao": "tk_lista", "ticket": tk("999")}).get("erro")), "operador nao autorizado = negado")
ok("título" in str(cli("abrir", {"email": EM, "nome": "Ronaldo", "tipo": "duvida", "urgencia": "media", "titulo": "abc", "descricao": "descricao longa o bastante"}).get("erro")), "titulo curto = recusado")
# abrir
r = cli("abrir", {"email": EM, "nome": "Ronaldo Bueno", "tipo": "duvida", "urgencia": "baixa", "titulo": "[TESTE SUPORTE] teste automatico do suporte",
                  "descricao": "Chamado de teste automatico da integracao de suporte do Nexo. Pode ignorar; sera cancelado.", "tela": "rfq", "tela_nome": "Cotacoes",
                  "maestro": "8195", "navegador": "teste", "tamanho": "1366x768"})
ok(r.get("ok") == "S" and r.get("cod"), "abrir chamado (cliente via agente)", r)
cod = r.get("cod"); print("   chamado:", cod, r)
r = cli("meus", {"email": EM}); ok(r.get("ok") == "S" and any(t["cod"] == cod for t in r.get("tickets") or []), "meus chamados contem o novo", r)
ok(all("email" not in t for t in r.get("tickets") or []), "lista do cliente sem dados internos")
r = cli("ver", {"email": EM, "cod": cod}); ok(r.get("ok") == "S" and r["ticket"]["etapa"] == "novo" and r.get("historico"), "ver chamado (cliente)", r)
ok(all("interna" not in h for h in r.get("historico") or []), "historico do cliente sem observacao interna")
ok("encontrado" in str(cli("ver", {"email": "outra.pessoa@x.com", "cod": cod}).get("erro")), "outro usuario nao ve o chamado")
ok("encontrado" in str(cli("ver", {"email": EM, "cod": cod}, pre="iagentics").get("erro")), "outro ambiente nao ve o chamado")
r = mgr("tk_lista"); t = [x for x in r.get("tickets") or [] if x["cod"] == cod]
ok(r.get("ok") == "S" and t and t[0]["email"] == EM and t[0]["maestro"] == "8195", "Manager: lista com dados internos", r)
r = mgr("tk_ver", cod=cod); ok(r.get("ok") == "S" and any("Contexto tecnico" in (h.get("interna") or "") for h in r.get("historico") or []), "Manager: detalhe com contexto tecnico interno", r)
r = mgr("tk_atribuir", cod=cod, operador="4"); ok(r.get("ok") == "S" and r["ticket"]["responsavel"] == "4", "atribuir ao operador 4", r)
r = mgr("tk_mover", cod=cod, etapa="correcao", mensagem="", interna="nota interna do teste", notificar="N"); ok(r.get("ok") == "S" and r["ticket"]["etapa"] == "correcao", "mover para Em correcao (nota interna)", r)
ok(mgr("tk_mover", cod=cod, etapa="xyz").get("ok") == "N", "etapa invalida = recusada")
r = mgr("tk_comentar", cod=cod, texto="comentario interno do teste", interna="S"); ok(r.get("ok") == "S", "nota interna (comentario)", r)
r = mgr("tk_mover", cod=cod, etapa="validacao", mensagem="", notificar="N"); ok(r.get("ok") == "S", "mover para Validacao (status Aguardando Cliente)", r)
r = cli("responder", {"email": EM, "cod": cod, "texto": "resposta do cliente no teste"}); ok(r.get("ok") == "S" and r["ticket"]["etapa"] == "triagem", "cliente responde em Validacao -> volta para Triagem", r)
r = mgr("tk_config"); ok(r.get("ok") == "S" and r["config"].get("equipe") and r.get("operadores"), "config: le equipe e operadores", r)
cfg = r.get("config") or {}
r = mgr("tk_config", salvar={"equipe": cfg.get("equipe"), "observadores": cfg.get("observadores"), "sla": cfg.get("sla"), "homologacao": cfg.get("homologacao"), "limite_dia": cfg.get("limite_dia")})
ok(r.get("ok") == "S" and r["config"]["equipe"] == cfg.get("equipe"), "config: salvar e reler", r)
ok("Auto Fix" in str(mgr("tk_fix_prod", cod=cod, confirmacao="APLICAR").get("erro")) or mgr("tk_fix_prod", cod=cod, confirmacao="APLICAR").get("ok") == "N", "Auto Fix sem proposta = recusado")
r = mgr("tk_mover", cod=cod, etapa="cancelado", mensagem="Chamado de teste cancelado.", notificar="N"); ok(r.get("ok") == "S" and r["ticket"]["etapa"] == "cancelado", "cancelar", r)
r = mgr("tk_ver", cod=cod); ok(r.get("ok") == "S" and r["ticket"]["status_nome"].lower().startswith("cancel"), "status nativo = Cancelado", r.get("ticket", {}).get("status_nome"))
hs = [h["status"] for h in r.get("historico") or []]; print("   historico nativo:", hs)
print("\n%d falha(s); chamado de teste %s (cancelado)" % (len(F), cod)); sys.exit(1 if F else 0)
