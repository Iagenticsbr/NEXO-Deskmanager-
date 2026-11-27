# -*- coding: utf-8 -*-
"""Testes offline do DeskMail (usa o Sandbox). Uso: python tools/teste_sandbox.py"""
import os, sys, re, hmac, hashlib, email as _email
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sandbox import Sandbox, FakeSMTP, FakeIMAPSock

falhas = []


def ok(cond, msg):
    print(("  OK  " if cond else "FALHA ") + msg)
    if not cond:
        falhas.append(msg)


def html_de(msg_str):
    m = _email.message_from_string(msg_str)
    for part in m.walk():
        if part.get_content_type() == "text/html":
            return part.get_payload(decode=True).decode("utf-8", "replace")
    return ""


sb = Sandbox()
print("== Config SMTP ==")
sb.chamar("api", {"acao": "cfg_salvar", "tipo": "smtp", "host": "smtp.ex.com", "porta": "587", "seguranca": "starttls",
                  "usuario": "u@ex.com", "senha": "segredo123", "remetente": "u@ex.com", "nome_remetente": "Equipe"})
r = sb.chamar("api", {"acao": "cfg_ler"})
ok(r["smtp"]["host"] == "smtp.ex.com" and r["smtp"]["tem_senha"] == "S" and "senha_cif" not in r["smtp"], "SMTP salvo e senha nao ecoada")
r = sb.chamar("api", {"acao": "smtp_testar", "enviar_para": "teste@ex.com"})
ok(r["ok"] == "S" and r["enviado"] == "teste@ex.com", "smtp_testar enviou e-mail de teste")

print("== Template ==")
sb.chamar("api", {"acao": "template_salvar", "nome": "Oferta", "assunto": "Oi %nome%", "html": '<p>Ola %nome%</p>'})
r = sb.chamar("api", {"acao": "template_listar"})
ok(len(r["templates"]) == 1 and r["templates"][0]["assunto"] == "Oi %nome%", "template salvo e lido")

print("== Campanha ==")
r = sb.chamar("api", {"acao": "campanha_salvar", "nome": "Campanha 1", "assunto": "Oi %nome%",
                      "html": '<p>Ola %nome%!</p><p><a href="https://loja.com/promo">Ver promo</a></p>',
                      "destinatarios_texto": "Ana <ana@ex.com>\nBruno <bruno@ex.com>\nana@ex.com\ninvalido@@x",
                      "opcoes": {"rastrear_abertura": True, "rastrear_clique": True, "rodape_descadastro": True}})
camp_k = r["chave"]
ok(r["destinatarios"] == 2, "destinatarios deduplicados e validados (2): %s" % r["destinatarios"])

FakeSMTP.enviados = []
sb.chamar("api", {"acao": "campanha_iniciar", "chave": camp_k})
ok(len(FakeSMTP.enviados) == 2, "2 e-mails enviados no lote: %d" % len(FakeSMTP.enviados))
msg0_raw = FakeSMTP.enviados[0]["msg"]
hdr0 = _email.message_from_string(msg0_raw)
html0 = html_de(msg0_raw)
ok("dm." in (hdr0.get("Message-ID") or ""), "Message-ID com token de rastreio presente")
ok("get=true&c=" in html0 and "get=true&e=" in html0, "pixel de abertura e link de clique inseridos")
ok("%nome%" not in html0, "campo de mesclagem %nome% substituido")

print("== Rastreio: abertura, clique, descadastro ==")
muid = re.search(r"e=([0-9a-f]+)&s=([0-9a-f]+)", html0)
uid, sig = muid.group(1), muid.group(2)
sb.chamar("rastreio", {"e": uid, "s": sig, "get": "true"}, com_ticket=False)
sb.chamar("rastreio", {"e": uid, "s": sig, "get": "true"}, com_ticket=False)
mclk = re.search(r"c=([0-9a-f]+)&s=([0-9a-f]+)&l=(\d+)", html0)
rc = sb.chamar("rastreio", {"c": mclk.group(1), "s": mclk.group(2), "l": mclk.group(3), "get": "true"}, com_ticket=False)
ok("loja.com/promo" in rc["resto"], "clique redireciona para o link original")
html1 = html_de(FakeSMTP.enviados[1]["msg"])
mu = re.search(r"u=([0-9a-f]+)&s=([0-9a-f]+)", html1)
ru = sb.chamar("rastreio", {"u": mu.group(1), "s": mu.group(2), "get": "true"}, com_ticket=False)
ok("Descadastro confirmado" in ru["resto"], "pagina de descadastro exibida")
sb.chamar("rastreio", {"e": uid, "s": "00000000", "get": "true"}, com_ticket=False)

print("== Monitor ==")
r = sb.chamar("api", {"acao": "monitor", "chave": camp_k})
t = r["totais"]
ok(t["enviados"] == 2, "monitor conta 2 enviados")
ok(t["aberturas"] == 1, "monitor conta 1 abertura (uid valido): %d" % t["aberturas"])
ok(t["cliques"] == 1, "monitor conta 1 clique")
ok(t["descadastros"] == 1, "monitor conta 1 descadastro")
ok("ana@ex.com" in [x["email"] for x in r["envios"]], "lista de envios tem os destinatarios")

print("== Supressao bloqueia reenvio ==")
r = sb.chamar("api", {"acao": "campanha_salvar", "nome": "Campanha 2", "assunto": "Oi",
                      "html": "<p>oi</p>", "destinatarios_texto": "bruno@ex.com\nana@ex.com", "opcoes": {}})
FakeSMTP.enviados = []
sb.chamar("api", {"acao": "campanha_iniciar", "chave": r["chave"]})
ok(len(FakeSMTP.enviados) == 1, "descadastrado (bruno) foi pulado; so ana recebeu: %d" % len(FakeSMTP.enviados))

print("== IMAP: resposta e bounce ==")
sb.chamar("api", {"acao": "cfg_salvar", "tipo": "imap", "host": "imap.ex.com", "porta": "993", "usuario": "u@ex.com", "senha": "s", "ativo": True})
tab_env = sb.tabs[sb.st["tables"]["envios"]["tid"]]
uids = [x.get("Campo26") for x in tab_env.values() if x.get("Campo30") == "enviado"]
sb.fake_sock = FakeIMAPSock(uids[0], uids[-1])
r = sb.chamar("api", {"acao": "cron", "chave": hmac.new(sb.secret.encode(), b"cron", hashlib.sha256).hexdigest()})
ok(r["imap"].get("respostas", 0) >= 1, "IMAP detectou resposta: %s" % r["imap"])
ok(r["imap"].get("bounces", 0) >= 1, "IMAP detectou bounce: %s" % r["imap"])
supr = sb.chamar("api", {"acao": "supressao_listar"})
ok(any(s["motivo"] == "bounce" for s in supr["lista"]), "bounce entrou na supressao")

print("\n%d falha(s)" % len(falhas))
sys.exit(1 if falhas else 0)
