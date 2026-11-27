# -*- coding: utf-8 -*-
"""Verificacao AO VIVO do DeskMail no ambiente real (iagentics), sem enviar e-mail de verdade
(nao ha SMTP autorizado). Prova: pagina + ticket, API autenticada (CRUD real nas Tables) e o
rastreio PUBLICO gravando abertura/clique/descadastro em um envio de teste que o proprio script cria e apaga.
Uso: python tools/verif_ao_vivo.py"""
import os, sys, json, time, base64, hmac, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, SEGREDOS, carregar
import requests

st, sg = carregar(ESTADO), carregar(SEGREDOS)
SEG = sg["segredo"]
A = Amb(); A.login()
falhas = []


def ok(cond, msg):
    print(("  OK  " if cond else "FALHA ") + msg)
    if not cond:
        falhas.append(msg)


def ticket(op="4", perfil="4"):
    m = "%s|%s|%d" % (op, perfil, int(time.time()) + 3600)
    return m + "|" + hmac.new(SEG.encode(), m.encode(), hashlib.sha256).hexdigest()


def sig_uid(uid):
    return hmac.new(SEG.encode(), ("uid|" + uid).encode(), hashlib.sha256).hexdigest()[:12]


def cols(nome):
    return st["tables"][nome]["cols"]


def tid(nome):
    return st["tables"][nome]["tid"]


urls = {}
for k, ch in st["maestros"].items():
    d, f = A.pull(ch)
    urls[k] = {"post": d["TMaestro"]["Token"], "get": d["TMaestro"]["TokenGet"]}

print("== Pagina e ticket ==")
g = requests.get(urls["interface"]["get"], timeout=90).json()
pg_direto = base64.b64decode(g["base64"]).decode("utf-8") if g.get("base64") else ""
ok(g.get("type") == "text/html" and 'TICKET=""' in pg_direto, "GET direto serve a pagina sem ticket")
j = requests.post(urls["interface"]["post"], json={"operador_cod": "4", "perfil_cod": "4"}, timeout=90).json()
ok(j.get("type") == "text/html", "POST do Painel devolve {type, base64}")
html = base64.b64decode(j["base64"]).decode("utf-8")
ok('TICKET="4|' in html, "pagina vem com ticket do operador 4")


def api(acao, **p):
    p.update({"acao": acao, "ticket": ticket()})
    return requests.post(urls["api"]["post"], json=p, timeout=120).json()


print("== API autenticada (Tables reais) ==")
r = api("sessao")
ok(r.get("ok") == "S", "sessao responde (auth do ambiente OK): %s" % (r.get("erro") or ""))
r = api("template_salvar", nome="[TESTE LIVE] Oferta", assunto="Oi %nome%", html="<p>Ola %nome%</p>")
tpl_k = r.get("chave")
ok(r.get("ok") == "S" and tpl_k, "template criado")
r = api("campanha_salvar", nome="[TESTE LIVE] Campanha", assunto="Oi %nome%",
        html='<p>Ola %nome%</p><p><a href="https://iagentics.com.br/promo">ver</a></p>',
        destinatarios_texto="Fulano <fulano@exemplo.com>\nfulano@exemplo.com", opcoes={})
camp_k = r.get("chave")
ok(r.get("ok") == "S" and r.get("destinatarios") == 1, "campanha criada com 1 destinatario (dedup): %s" % r)

print("== Rastreio PUBLICO real (abertura, clique, descadastro) ==")
uid = __import__("uuid").uuid4().hex[:16]
sig = sig_uid(uid)
# cria um envio de teste direto na Table (simula um e-mail ja enviado desta campanha)
ce = cols("envios")
A.put_row(tid("envios"), {"Chave": "", ce["uid"]: uid, ce["campanha_k"]: camp_k, ce["email"]: "fulano@exemplo.com",
                          ce["nome"]: "Fulano", ce["status"]: "enviado", ce["enviado_em"]: "2026-10-24 17:00:00",
                          ce["aberturas"]: "0", ce["cliques"]: "0"})
# grava os links da campanha (para o clique resolver o destino)
cc = cols("campanhas")
A.put_row(tid("campanhas"), {"Chave": camp_k, cc["links_json"]: "z:" + base64.urlsafe_b64encode(__import__("zlib").compress(json.dumps(["https://iagentics.com.br/promo"]).encode(), 9)).decode()})
gt = urls["rastreio"]["get"]
ra = requests.get(gt + "&e=" + uid + "&s=" + sig, timeout=90)
ok(ra.status_code == 200, "pixel de abertura responde 200 (%s)" % ra.headers.get("content-type"))
rc = requests.get(gt + "&c=" + uid + "&s=" + sig + "&l=0", timeout=90, allow_redirects=False)
ok("iagentics.com.br/promo" in rc.text, "clique devolve HTML de redirect para o link original")
ru = requests.get(gt + "&u=" + uid + "&s=" + sig, timeout=90)
ok("Descadastro" in ru.text, "descadastro devolve pagina de confirmacao")
# sig invalido nao deve registrar nada novo
requests.get(gt + "&e=" + uid + "&s=errado", timeout=90)
time.sleep(1.5)
# le o envio de volta
linha = [x for x in A.rows(tid("envios")) if str(x.get(ce["uid"])) == uid]
ev = linha[0] if linha else {}
ok(bool(ev.get(ce["aberto_em"])), "abertura gravada no envio")
ok(bool(ev.get(ce["clicado_em"])), "clique gravado no envio")
ok(bool(ev.get(ce["descadastro_em"])), "descadastro gravado no envio")
cs = cols("supressao")
supr = [x for x in A.rows(tid("supressao")) if str(x.get(cs["email"])) == "fulano@exemplo.com"]
ok(bool(supr), "e-mail entrou na lista de supressao")

print("== Monitor reflete os eventos ==")
r = api("monitor", chave=camp_k)
t = r.get("totais", {})
ok(t.get("aberturas") == 1 and t.get("cliques") == 1 and t.get("descadastros") == 1, "monitor: 1 abertura, 1 clique, 1 descadastro: %s" % t)

print("== Limpeza ==")
if ev.get("Chave") or (linha and linha[0].get("Chave")):
    A.del_row(tid("envios"), (ev.get("Chave") or linha[0].get("Chave")))
for x in supr:
    A.del_row(tid("supressao"), x.get("Chave"))
api("campanha_apagar", chave=camp_k)
api("template_apagar", chave=tpl_k)
print("removidos objetos de teste")

print("\n%d falha(s)" % len(falhas))
sys.exit(1 if falhas else 0)
