# -*- coding: utf-8 -*-
"""IAG-309: patch do PARSE_SalvarConfigNexo da Central de Compradores (8784 / hmg 8545): aceita a chave
parecer_prazo_dias (prazo padrao do parecer tecnico, 1 a 30 dias uteis), no mesmo formato do destravar_dias ({"valor": n})."""

MARCA = "parecer_prazo_dias"

A1 = 'PERMITIDAS = ("aprovacao_gestor", "destravar_dias")'
B1 = 'PERMITIDAS = ("aprovacao_gestor", "destravar_dias", "parecer_prazo_dias")'
A2 = '''  if chave == "destravar_dias":
   try:
    _val = int(b.get("valor", 3))
   except Exception:
    _val = 3
   if _val < 1:
    _val = 1
   _payload = {"valor": _val}'''
B2 = '''  if chave in ("destravar_dias", "parecer_prazo_dias"):
   try:
    _val = int(b.get("valor", 3))
   except Exception:
    _val = 3
   if _val < 1:
    _val = 1
   if chave == "parecer_prazo_dias" and _val > 30:
    _val = 30
   _payload = {"valor": _val}'''


def patch(src):
    assert MARCA not in src, "IAG-309 ja aplicado no SalvarConfigNexo"
    for a in (A1, A2):
        assert src.count(a) == 1, "trecho mudou: %r" % a[:60]
    return src.replace(A1, B1).replace(A2, B2)
