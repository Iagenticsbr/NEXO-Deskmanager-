# -*- coding: utf-8 -*-
"""Gera mia-spend/deploy.py a partir do deploy do painel, para o 8545 (so PARSE_MiaComando)."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(AQUI, "..", "painel-gestor", "deploy.py"), encoding="utf-8").read()
for a, b in [
    ('"""Publica o painel do gestor no Maestro 8543 (iagenticshmg). So hmg.', '"""MIA /spend por usuario: publica PARSE_MiaComando no Maestro 8545 (iagenticshmg). So hmg.'),
    ('CHAVE = "8543"', 'CHAVE = "8545"'),
    ('NOME_ESPERADO = "Nexo - Spend - Torre de Controle Geral"', 'NOME_ESPERADO = "Nexo - Central de Compradores"'),
    ('BLOCOS = ["PARSE_Dashboards", "PARSE_Page_Html", "PARSE_Historicos"]', 'BLOCOS = ["PARSE_MiaComando"]'),
    ('os.path.join(AQUI, "live", "8543_original.json")', 'os.path.join(AQUI, "live", "8545_original.json")'),
    ('"IAG-316" in b_at["jsonata"]', '"IAG-SPEND-USUARIO" in b_at["jsonata"]'),
    ('"8543-antes-%s.json"', '"8545-antes-%s.json"'),
    ('timeout=120)', 'timeout=300)'),
    ('for t in range(30):', 'for t in range(60):'),
]:
    assert a in s, a
    s = s.replace(a, b)
open(os.path.join(AQUI, "deploy.py"), "w", encoding="utf-8").write(s)
print("ok")
