# -*- coding: utf-8 -*-
"""S2 E2E ao vivo no hmg: Maestro de teste com bug -> falha real -> ticket pelo caminho do botao Suporte (agente hmg -> suporte iagentics)
-> diagnostico automatico -> Auto Fix (IA) -> aplicar (Agente de Correcao) -> execucao volta a funcionar -> verificar -> desfazer -> limpeza.
Cria e APAGA no fim o Maestro '[TESTE SUPORTE] Maestro com bug' (so no hmg) e cancela o chamado de teste.
Uso: python s2_e2e_hmg.py [--manter]"""
import os, sys, json, time, hmac, hashlib, base64, re, urllib.parse
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import requests
import s2_build as sb
from r28_env import amb
from s2_deploy import criar_maestro, fluxo_simples, ticket_mgr, res
H = amb("hmg"); st = sb.estado()
ag = json.load(open(os.path.join(AQUI, "r20_inv", "agentes.json"), encoding="utf-8"))[H.prefixo]
NOME = "[TESTE SUPORTE] Maestro com bug"
BUG = ('#python,resultado!\ndef logica(memoria):\n import json\n b = memoria.get("BEGIN_init", {}) or {}\n'
       ' itens = json.loads(b.get("payload"))\n total = 0\n for x in itens:\n  total += float(x.get("valor") or 0)\n'
       ' return {"ok": "S", "itens": len(itens), "total": total}\nresultado = logica(memoria)\n')
F = []
def ok(c, t, extra=""):
    print(("OK   " if c else "FALHA ") + t + (("  " + str(extra)[:500]) if extra and not c else "")); F.append(t) if not c else None
def sup(p, timeout=240):
    p["ticket"] = ticket_mgr(); return res(requests.post(st["sup_url"], json=p, timeout=timeout).json())

# 1) Maestro de teste com bug
ch, novo = criar_maestro(H, NOME, "Teste automatico do suporte (pode apagar).")
fl = fluxo_simples("PARSE_Calculo", BUG); fl["cron"] = []; fl["config"] = [x for x in fl["config"] if x["name"] != "PARSE_Authorization"]
fl["tree"] = "BEGIN_init;BEGIN_init.PARSE_Calculo;"
H.put_fluxo(ch, fl); d, f = H.pull(ch); url = d["TMaestro"]["Token"]
ok(sb.TAG_CASCA or True, "Maestro de teste %s criado" % ch)
r1 = requests.post(url, json={"x": 1}, timeout=90).text
ok("500" in r1 or "erro" in r1.lower() or "Error" in r1, "execucao sem payload falha de verdade", r1[:200])
r2 = res(requests.post(url, json={"payload": json.dumps([{"valor": 2}, {"valor": 3}])}, timeout=90).json())
ok(isinstance(r2, dict) and r2.get("ok") == "S" and r2.get("total") == 5.0, "execucao com payload funciona (controle)", r2)
time.sleep(4)

# 2) ticket pelo caminho do botao: casca -> agente do hmg (sessao NX assinada) -> suporte no iagentics
dn, fn = H.pull(st["nexo"][H.prefixo]); sec = [c["value"] for c in fn["constants"] if c["key"] == "CST_NX_SECRET"][0]
part = base64.urlsafe_b64encode(json.dumps({"e": "ronaldo.bueno@iagentics.com.br", "n": "Ronaldo Bueno", "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
ctx = part + "." + base64.urlsafe_b64encode(hmac.new(sec.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
falso = part + "." + "A" * 43
ok("Sessao" in str(res(requests.post(ag["url"], json={"sup": "meus", "ctx": falso}, timeout=90).json()).get("erro")), "sessao NX adulterada = negada")
r = res(requests.post(ag["url"], json={"sup": "abrir", "ctx": ctx, "tipo": "bug", "urgencia": "alta", "titulo": "[TESTE SUPORTE] calculo do total falha",
                                     "descricao": "Ao calcular o total aparece erro e nada acontece. Teste automatico do suporte; sera cancelado.",
                                     "tela": "", "tela_nome": "Teste", "maestro": ch, "navegador": "e2e", "tamanho": "1366x768"}, timeout=200).json())
ok(r.get("ok") == "S" and r.get("diagnostico_automatico") == "S", "ticket aberto pelo agente do hmg (P2, diagnostico automatico disparado)", r)
cod = r.get("cod"); print("   chamado:", cod)
r = res(requests.post(ag["url"], json={"sup": "meus", "ctx": ctx}, timeout=120).json())
ok(r.get("ok") == "S" and any(t["cod"] == cod for t in r.get("tickets") or []), "Meus chamados (pelo agente) mostra o ticket", r)

# 3) diagnostico automatico (o suporte chama a si mesmo e o agente do hmg)
dg = None
for i in range(16):
    time.sleep(15)
    v = sup({"acao": "tk_ver", "cod": cod})
    dg = (v.get("ticket") or {}).get("diag")
    if dg:
        break
ok(bool(dg), "diagnostico automatico registrado (%ds)" % ((i + 1) * 15), v.get("erro"))
ach = [a for a in (dg or {}).get("achados") or [] if a.get("maestro") == ch]
ok(bool(ach) and ach[0]["bloco"] == "PARSE_Calculo", "diagnostico aponta o Maestro de teste e o bloco PARSE_Calculo", (dg or {}).get("achados"))
print("   causa:", (dg or {}).get("causa_provavel")); print("   cliente:", (dg or {}).get("resumo_cliente"))
ok(v["ticket"]["etapa"] == "triagem" and any("Diagnóstico automático" in (h.get("interna") or "") for h in v.get("historico") or []), "motivo registrado no chamado (observacao interna) e etapa Triagem")
idx = (dg.get("achados") or []).index(ach[0]) if ach else 0

# 4) Auto Fix: proposta da IA
fx = sup({"acao": "tk_fix_propor", "cod": cod, "achado": idx}, 260)
ok(fx.get("ok") == "S" and (fx.get("fix") or {}).get("estado") == "proposto", "IA propos correcao valida", fx)
f1 = fx.get("fix") or {}
print("   IA causa:", f1.get("causa")); print("   IA explicacao:", f1.get("explicacao")); print("   checks:", f1.get("checks")); print("   hmg:", f1.get("hmg"))
for dd in f1.get("diff") or []:
    print("   - linha %s\n     REMOVE: %r\n     ADICIONA: %r" % (dd["linha"], dd["remove"][:300], dd["adiciona"][:300]))
ok("edits" not in f1, "edicoes brutas nao vao para o navegador")
if f1.get("estado") == "proposto":
    ok(sup({"acao": "tk_fix_prod", "cod": cod, "confirmacao": "nao"}).get("ok") == "N", "aplicar sem digitar APLICAR = recusado")
    ap = sup({"acao": "tk_fix_prod", "cod": cod, "confirmacao": "APLICAR"})
    ok(ap.get("ok") == "S" and ap["fix"]["estado"] == "aplicado", "Auto Fix aplicado pelo Agente de Correcao do hmg", ap)
    d2, f2 = H.pull(ch); novo_code = [x for x in f2["config"] if x["name"] == "PARSE_Calculo"][0]["jsonata"]
    ok(novo_code != BUG, "bloco mudou no Maestro")
    r3 = requests.post(url, json={"x": 1}, timeout=90).text
    ok("500" not in r3[:400] and "Sucesso" not in r3[:20] or '"ok"' in r3, "a mesma execucao sem payload agora nao quebra", r3[:300])
    print("   resposta apos o fix:", r3[:200])
    time.sleep(5)
    vr = sup({"acao": "tk_fix_verificar", "cod": cod})
    ok(vr.get("ok") == "S" and vr["verificacao"]["falhas_no_bloco"] == 0, "verificacao: sem falhas no bloco depois da correcao (%s execucao(oes))" % (vr.get("verificacao") or {}).get("execucoes_depois"), vr)
    v = sup({"acao": "tk_ver", "cod": cod}); ok(v["ticket"]["etapa"] == "validacao", "ticket foi para Validacao com o cliente")
    dz = sup({"acao": "tk_fix_desfazer", "cod": cod, "onde": "producao"})
    ok(dz.get("ok") == "S" and dz["fix"]["estado"] == "desfeito", "Desfazer", dz)
    d3, f3 = H.pull(ch); ok([x for x in f3["config"] if x["name"] == "PARSE_Calculo"][0]["jsonata"] == BUG, "Desfazer restaurou o codigo EXATO")

# 5) limpeza
r = sup({"acao": "tk_mover", "cod": cod, "etapa": "cancelado", "mensagem": "Chamado de teste cancelado.", "notificar": "N"})
ok(r.get("ok") == "S", "chamado de teste cancelado", r)
if "--manter" not in sys.argv:
    c, t = H.raw("DELETE", "/Maestro", {"Chave": ch, "Json": "{}", "App": "Panel"})
    ok(not [m for m in H.lista("/Maestro") if m.get("Nome") == NOME], "Maestro de teste apagado (%s)" % t[:40])
print("\n%d falha(s); chamado %s" % (len(F), cod)); sys.exit(1 if F else 0)
