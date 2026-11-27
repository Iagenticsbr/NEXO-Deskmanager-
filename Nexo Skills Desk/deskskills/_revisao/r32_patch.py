# -*- coding: utf-8 -*-
"""R32 - RFQ Agent (8195 iagentics / 8531 hmg), bloco PARSE_Page_Html.
Pedido: dentro da RFQ, inverter as abas Mapa e Propostas (Propostas vem antes do Mapa),
tanto nos botoes das abas quanto na navegacao Anterior/Proximo.
Pre-requisito: R31 (resumo RC/RFQ no cabecalho). fn() aplica o R31 antes se ainda nao estiver.
fn(html) -> html e puro (sem rede)."""
import r31_patch

ABAS_DE = ('<button class="tab" data-tab="mapa" onclick="tab(\'mapa\')">Mapa</button>\n'
           '<button class="tab" data-tab="prop" onclick="tab(\'prop\')">Propostas</button>')
ABAS_PARA = ('<button class="tab" data-tab="prop" onclick="tab(\'prop\')">Propostas</button>\n'
             '<button class="tab" data-tab="mapa" onclick="tab(\'mapa\')">Mapa</button>')
CORPOS_DE = ('<div class="tab-body" id="tb_mapa" style="display:none"></div>\n'
             '<div class="tab-body" id="tb_prop" style="display:none"></div>')
CORPOS_PARA = ('<div class="tab-body" id="tb_prop" style="display:none"></div>\n'
               '<div class="tab-body" id="tb_mapa" style="display:none"></div>')
ORDEM_DE = "var ETAPAS_ORDEM=['forn','mapa','prop','oc'];"
ORDEM_PARA = "var ETAPAS_ORDEM=['forn','prop','mapa','oc'];"
MARCA = "<!-- R32-PROP-ANTES-MAPA -->"


def fn(html):
    assert MARCA not in html, "R32 ja aplicado"
    if r31_patch.MARCA not in html:
        html = r31_patch.fn(html)
    html = r31_patch._troca(html, ABAS_DE, ABAS_PARA, "abas Mapa/Propostas")
    html = r31_patch._troca(html, CORPOS_DE, CORPOS_PARA, "corpos Mapa/Propostas")
    html = r31_patch._troca(html, ORDEM_DE, ORDEM_PARA, "ETAPAS_ORDEM")
    html = html.replace(r31_patch.MARCA, r31_patch.MARCA + MARCA, 1)
    return html


if __name__ == "__main__":
    import os
    from dm_deploy import node_check
    aqui = os.path.dirname(os.path.abspath(__file__))
    for nome in ("iagentics_8195", "hmg_8531"):
        p = os.path.join(aqui, "r31_live", "%s__PARSE_Page_Html.txt" % nome)
        a = open(p, encoding="utf-8").read(); b = fn(a)
        print("%s: %d -> %d bytes, node --check OK: %d" % (nome, len(a), len(b), node_check(b, "r32_" + nome)))
