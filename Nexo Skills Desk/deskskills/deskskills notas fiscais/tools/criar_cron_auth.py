# -*- coding: utf-8 -*-
"""Cria (uma vez) o cron de autenticacao proprio do app: CRON_nexospend_auth.
Copia o Request do cron de autenticacao existente sem imprimir segredos. Nao altera o cron original."""
import os, sys, json, re, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, carregar, salvar
NOME = "CRON_nexospend_auth"
A = Amb(); A.login()
st = carregar(ESTADO)
ex = [c for c in A.lista("/CronMaestro") if c.get("Nome") == NOME]
if ex:
    st["cron_auth"] = str(ex[0]["Chave"]); salvar(ESTADO, st)
    print("ja existe:", st["cron_auth"]); sys.exit(0)
orig = A.um("/CronMaestro", "000003")
t, tc = orig["TCronMaestro"], orig["TCron"]
dados = {"TCronMaestro": {"Chave": "", "Nome": NOME, "Tipo": str(t["Tipo"]), "Request": t["Request"], "ResponseModel": t["ResponseModel"]},
         "TCron": {"Timer": tc["Timer"], "Ativar": "S", "TimeZone": tc.get("TimeZone") or "America/Sao_Paulo"}}
c, resp = A.raw("PUT", "/CronMaestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False), safe="") + "&Menu=CronMaestro&App=Panel")
print("criacao:", c, resp[:60])
ex = [c for c in A.lista("/CronMaestro") if c.get("Nome") == NOME]
assert ex, "cron nao apareceu na lista"
st["cron_auth"] = str(ex[0]["Chave"]); salvar(ESTADO, st)
print("cron criado:", st["cron_auth"], ex[0].get("ProximoEnvio"))
