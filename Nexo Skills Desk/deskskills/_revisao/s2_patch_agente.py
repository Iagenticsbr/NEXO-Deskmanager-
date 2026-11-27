# -*- coding: utf-8 -*-
"""S2: aplica (uma vez) as acoes de suporte da v1.3 no fonte do Agente de Gestao (r24_agente_backend.py)."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(AQUI, "r24_agente_backend.py")
s = open(p, encoding="utf-8").read()
if "def sup_usuario" in s:
    print("ja aplicado"); raise SystemExit
def troca(a, n):
    global s
    assert s.count(a) == 1, "ancora nao unica: %r" % a[:60]
    s = s.replace(a, n)
troca(" import requests, json, re, time, hmac, hashlib, base64\n", " import requests, json, re, time, hmac, hashlib, base64, ast\n")
troca(' VERSAO = "1.2"\n', ' VERSAO = "1.3"\n')
novo = open(os.path.join(AQUI, "s2_agente_suporte.py"), encoding="utf-8").read()
troca(' try:\n  acao, par = autenticar()\n  TK = token()\n  p = "__PREFIXO__"\n  HOST["p"] = p; HOST["h"] = "https://%s.desk.ms" % p\n',
      novo + ' try:\n  p = "__PREFIXO__"\n  HOST["p"] = p; HOST["h"] = "https://%s.desk.ms" % p\n  if b.get("sup"):\n   TK = token()\n   return sup_usuario()\n  acao, par = autenticar()\n  TK = token()\n')
troca('  if acao == "satisfacao":\n   return a_satisfacao(par)\n',
      '  if acao == "satisfacao":\n   return a_satisfacao(par)\n  if acao == "diagnostico":\n   return a_diagnostico(par)\n  if acao == "codigo_bloco":\n   return a_codigo_bloco(par)\n')
open(p, "w", encoding="utf-8").write(s)
print("ok", len(s))
