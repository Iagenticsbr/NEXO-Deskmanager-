# -*- coding: utf-8 -*-
"""R28: conexao com o ambiente. O maestro-desk-manager/.env (iagentics) foi sobrescrito em 16/10 03:13 (conteudo invalido);
enquanto nao for restaurado, o iagentics usa o .env.recuperado (mesmo prefixo, login conferido). Nao imprime segredos."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb


def amb(nome):
    if nome in ("iagentics", "recuperado"):
        try:
            a = Amb("iagentics"); a.login(); return a
        except Exception:
            a = Amb("recuperado"); a.nome = "iagentics"; a.login()
            assert a.prefixo == "iagentics", a.prefixo
            return a
    a = Amb(nome); a.login(); return a
