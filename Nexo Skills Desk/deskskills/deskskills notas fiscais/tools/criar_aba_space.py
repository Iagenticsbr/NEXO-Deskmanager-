# -*- coding: utf-8 -*-
"""Cria/atualiza a aba 'Nexo Spend NF' no Space (igual a aba 'Nexo' do Nexo Compras: NomeAbaOper, Modal 9)
e o cron CRON_nexospend_sefaz (de hora em hora) que chama o Maestro Certificado e SEFAZ.
Nao altera o embed 000004 (Nexo Compras). Idempotente."""
import os, sys, json, hmac, hashlib, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, SEGREDOS, carregar, salvar
st, sg = carregar(ESTADO), carregar(SEGREDOS)
A = Amb(); A.login()
TIT = "Nexo Spend NF"
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
emb = {"Chave": st.get("embed_space") or (str(ex[0]["Chave"]) if ex else ""), "Titulo": TIT, "CodMaestro": st["maestros"]["space"],
       "NomeMenuPortal": "", "NomeMenuPortalEnUs": "", "NomeMenuPortalEs": "", "OrdemMenuPortal": "",
       "NomeMenuOper": "", "NomeMenuOperEnUs": "", "NomeMenuOperEs": "", "OrdemMenuOper": "",
       "App": "Panel", "NomeAbaOper": TIT, "NomeAbaOperEnUs": TIT, "NomeAbaOperEs": "", "OrdemAbaOper": "2", "Modal": "9"}
c, resp = A.raw("PUT", "/EmbedMaestro", "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": emb}, ensure_ascii=False), safe="") + "&Menu=EmbedMaestro&App=Panel")
print("embed:", c, resp[:80])
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
assert ex, "embed nao criado"
st["embed_space"] = str(ex[0]["Chave"]); salvar(ESTADO, st)
e = A.um("/EmbedMaestro", st["embed_space"]).get("TEmbedMaestro") or {}
print("embed %s: aba=%s ordem=%s modal=%s maestro=%s" % (st["embed_space"], e.get("NomeAbaOper"), e.get("OrdemAbaOper"), e.get("Modal"), e.get("CodMaestro")))
n4 = A.um("/EmbedMaestro", "000004").get("TEmbedMaestro") or {}
print("conferencia Nexo Compras 000004: aba=%s ordem=%s maestro=%s (inalterado)" % (n4.get("NomeAbaOper"), n4.get("OrdemAbaOper"), n4.get("CodMaestro")))
# cron da busca SEFAZ
NOME = "CRON_nexospend_sefaz"
url = A.pull(st["maestros"]["certificado"])[0]["TMaestro"]["Token"]
chave = hmac.new(sg["segredo"].encode(), b"cron-sefaz", hashlib.sha256).hexdigest()
req = json.dumps({"method": "POST", "header": [{"key": "Content-Type", "value": "application/json"}], "body": {"acao": "cron", "chave": chave}, "url": url})
exc = [x for x in A.lista("/CronMaestro") if x.get("Nome") == NOME]
dados = {"TCronMaestro": {"Chave": str(exc[0]["Chave"]) if exc else "", "Nome": NOME, "Tipo": "1", "Request": req, "ResponseModel": json.dumps({"ok": ""})},
         "TCron": {"Timer": "15 * * * ? ?", "Ativar": "S", "TimeZone": "America/Sao_Paulo"}}
c, resp = A.raw("PUT", "/CronMaestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False), safe="") + "&Menu=CronMaestro&App=Panel")
exc = [x for x in A.lista("/CronMaestro") if x.get("Nome") == NOME]
st["cron_sefaz"] = str(exc[0]["Chave"]); salvar(ESTADO, st)
print("cron sefaz:", st["cron_sefaz"], exc[0].get("ProximoEnvio"))
