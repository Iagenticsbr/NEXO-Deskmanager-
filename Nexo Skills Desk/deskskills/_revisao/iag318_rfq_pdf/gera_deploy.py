# -*- coding: utf-8 -*-
"""Gera rfq-pdf/deploy.py a partir do deploy do painel (mesma logica), trocando o Maestro para 8531."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(AQUI, "..", "painel-gestor", "deploy.py"), encoding="utf-8").read()
troca = [
    ('"""Publica o painel do gestor no Maestro 8543 (iagenticshmg). So hmg.', '"""IAG-318: publica o botao do PDF no Maestro 8531 RFQ Agent (iagenticshmg). So hmg.'),
    ('CHAVE = "8543"', 'CHAVE = "8531"'),
    ('NOME_ESPERADO = "Nexo - Spend - Torre de Controle Geral"', 'NOME_ESPERADO = "RFQ Agent"'),
    ('BLOCOS = ["PARSE_Dashboards", "PARSE_Page_Html"]', 'BLOCOS = ["PARSE_Page_Html"]'),
    ('os.path.join(AQUI, "live", "8543_original.json")', 'os.path.join(AQUI, "live", "8531_original.json")'),
    ('"IAG-316" in b_at["jsonata"]', '"IAG-318" in b_at["jsonata"]'),
    ('"8543-antes-%s.json"', '"8531-antes-%s.json"'),
    ('timeout=120)', 'timeout=240)'),
    ('for t in range(30):', 'for t in range(45):'),
]
for a, b in troca:
    assert a in s, a
    s = s.replace(a, b)
open(os.path.join(AQUI, "deploy.py"), "w", encoding="utf-8").write(s)
print("ok")
