# -*- coding: utf-8 -*-
"""Cria/atualiza o Embed 'NexoSpend NF' (menu do operador do Painel) e o cron diario do Motor (CRON_nexospend_motor, 06:00).
So mexe nos objetos do app (chaves em estado.json)."""
import os, sys, json, re, hmac, hashlib, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, SEGREDOS, carregar, salvar
st, sg = carregar(ESTADO), carregar(SEGREDOS)
A = Amb(); A.login()
TIT = "NexoSpend NF"
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
emb = {"Chave": st.get("embed") or (ex[0]["Chave"] if ex else ""), "Titulo": TIT, "CodMaestro": st["maestros"]["interface"], "NomeMenuPortal": "", "NomeMenuPortalEnUs": "",
       "NomeMenuPortalEs": "", "OrdemMenuPortal": "", "NomeMenuOper": "NexoSpend NF", "NomeMenuOperEnUs": "NexoSpend NF", "NomeMenuOperEs": "", "OrdemMenuOper": "",
       "App": "Panel", "NomeAbaOper": "", "NomeAbaOperEnUs": "", "NomeAbaOperEs": "", "OrdemAbaOper": "", "Modal": "1"}
c, resp = A.raw("PUT", "/EmbedMaestro", "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": emb}, ensure_ascii=False), safe="") + "&Menu=EmbedMaestro&App=Panel")
print("embed:", c, resp[:60])
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
st["embed"] = str(ex[0]["Chave"]); salvar(ESTADO, st)
e = A.um("/EmbedMaestro", st["embed"]).get("TEmbedMaestro") or {}
print("embed %s: menu=%s maestro=%s" % (st["embed"], e.get("NomeMenuOper"), e.get("CodMaestro")))
# cron do motor: HTTP direto no webhook do Motor com a chave interna
NOME = "CRON_nexospend_motor"
url = A.pull(st["maestros"]["motor"])[0]["TMaestro"]["Token"]
chave = hmac.new(sg["segredo"].encode(), b"cron", hashlib.sha256).hexdigest()
req = json.dumps({"method": "POST", "header": [{"key": "Content-Type", "value": "application/json"}], "body": {"acao": "cron", "chave": chave}, "url": url})
exc = [x for x in A.lista("/CronMaestro") if x.get("Nome") == NOME]
dados = {"TCronMaestro": {"Chave": str(exc[0]["Chave"]) if exc else "", "Nome": NOME, "Tipo": "1", "Request": req, "ResponseModel": json.dumps({"ok": ""})},
         "TCron": {"Timer": "0 6 * * ? ?", "Ativar": "S", "TimeZone": "America/Sao_Paulo"}}
c, resp = A.raw("PUT", "/CronMaestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False), safe="") + "&Menu=CronMaestro&App=Panel")
exc = [x for x in A.lista("/CronMaestro") if x.get("Nome") == NOME]
st["cron_motor"] = str(exc[0]["Chave"]); salvar(ESTADO, st)
print("cron motor:", st["cron_motor"], exc[0].get("ProximoEnvio"))
