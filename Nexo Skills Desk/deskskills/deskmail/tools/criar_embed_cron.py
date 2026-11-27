# -*- coding: utf-8 -*-
"""Cria/atualiza o Embed 'DeskMail' (menu do operador do Painel, Maestro interface) e o cron
CRON_deskmail_envio (de minuto em minuto) que chama a API com a acao interna 'cron'
(envia o proximo lote das campanhas e varre o IMAP). So mexe nos objetos do app."""
import os, sys, json, hmac, hashlib, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, SEGREDOS, carregar, salvar
st, sg = carregar(ESTADO), carregar(SEGREDOS)
A = Amb(); A.login()
TIT = "DeskMail"
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
emb = {"Chave": st.get("embed") or (str(ex[0]["Chave"]) if ex else ""), "Titulo": TIT, "CodMaestro": st["maestros"]["interface"],
       "NomeMenuPortal": "", "NomeMenuPortalEnUs": "", "NomeMenuPortalEs": "", "OrdemMenuPortal": "",
       "NomeMenuOper": "DeskMail", "NomeMenuOperEnUs": "DeskMail", "NomeMenuOperEs": "", "OrdemMenuOper": "",
       "App": "Panel", "NomeAbaOper": "", "NomeAbaOperEnUs": "", "NomeAbaOperEs": "", "OrdemAbaOper": "", "Modal": "1"}
c, resp = A.raw("PUT", "/EmbedMaestro", "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": emb}, ensure_ascii=False), safe="") + "&Menu=EmbedMaestro&App=Panel")
print("embed:", c, resp[:80])
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
assert ex, "embed nao criado"
st["embed"] = str(ex[0]["Chave"]); salvar(ESTADO, st)
e = A.um("/EmbedMaestro", st["embed"]).get("TEmbedMaestro") or {}
print("embed %s: menu=%s maestro=%s" % (st["embed"], e.get("NomeMenuOper"), e.get("CodMaestro")))
# cron de envio: HTTP direto no webhook da API com a chave interna
NOME = "CRON_deskmail_envio"
url = A.pull(st["maestros"]["api"])[0]["TMaestro"]["Token"]
chave = hmac.new(sg["segredo"].encode(), b"cron", hashlib.sha256).hexdigest()
req = json.dumps({"method": "POST", "header": [{"key": "Content-Type", "value": "application/json"}], "body": {"acao": "cron", "chave": chave}, "url": url})
exc = [x for x in A.lista("/CronMaestro") if x.get("Nome") == NOME]
dados = {"TCronMaestro": {"Chave": str(exc[0]["Chave"]) if exc else "", "Nome": NOME, "Tipo": "1", "Request": req, "ResponseModel": json.dumps({"ok": ""})},
         "TCron": {"Timer": "* * * * ? ?", "Ativar": "S", "TimeZone": "America/Sao_Paulo"}}
c, resp = A.raw("PUT", "/CronMaestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False), safe="") + "&Menu=CronMaestro&App=Panel")
print("cron envio:", c, resp[:80])
exc = [x for x in A.lista("/CronMaestro") if x.get("Nome") == NOME]
st["cron_envio"] = str(exc[0]["Chave"]); salvar(ESTADO, st)
print("cron envio:", st["cron_envio"], exc[0].get("ProximoEnvio"))
