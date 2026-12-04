# -*- coding: utf-8 -*-
"""IAG-308: tela do RFQ Agent (8195 / hmg 8531).
- patch_status: status "Em revisao tecnica" na lista, no filtro (STATUS_ORDEM/STATUS_LBL) e no Kanban/funil do redesenho
  R59 (grupo novo "revisao" entre "Analisar propostas" e "Em negociacao", cor propria, proxima acao "Acompanhar parecer")
- upgrade_dossie: bloco do parecer (v2 da IAG-309 -> v3) avisa quando o requisitante nao ve os precos"""
import front_8531_v2 as V2

MARCA3 = "/* IAG-308-PARECER-DOSSIE-V3 */"

ST = [
    ("'propostas preenchidas','em negociacao','em selecao','em aprovacao','fechada','cancelada'];",
     "'propostas preenchidas','em revisao tecnica','em negociacao','em selecao','em aprovacao','fechada','cancelada'];"),
    ("'propostas preenchidas':'Propostas preenchidas',",
     "'propostas preenchidas':'Propostas preenchidas','em revisao tecnica':'Em revis\\u00e3o t\\u00e9cnica',"),
    (" analisar:{t:'Analisar propostas',st:['propostas preenchidas']},\n",
     " analisar:{t:'Analisar propostas',st:['propostas preenchidas']},\n revisao:{t:'Em revis\\u00e3o t\\u00e9cnica',st:['em revisao tecnica']},\n"),
    ("var ORD=['preparar','aguardando','analisar','negociar','decidir','concluida'];",
     "var ORD=['preparar','aguardando','analisar','revisao','negociar','decidir','concluida'];"),
    (" if(g==='analisar')return {t:'Comparar propostas',tab:'mapa'};",
     " if(g==='analisar')return {t:'Comparar propostas',tab:'mapa'};\n if(g==='revisao')return {t:'Acompanhar parecer t\\u00e9cnico',tab:'oc'};"),
    ("--g-concluida:#009B3A}", "--g-concluida:#009B3A;--g-revisao:#C2410C}"),
    (".g-concluida{--gc:var(--g-concluida)}", ".g-concluida{--gc:var(--g-concluida)}.g-revisao{--gc:var(--g-revisao)}"),
]

JS = V2.JS.replace(V2.MARCA2, V2.MARCA2 + MARCA3, 1)
_R = [
    ("'+prazoTxt(d)+(d.mensagem?'<div class=\"ptd-s\">Mensagem: '",
     "'+prazoTxt(d)+(d.mostrar_precos==='N'?'<div class=\"ptd-s\">O requisitante n\\u00e3o v\\u00ea os pre\\u00e7os nesta revis\\u00e3o (Regras de cota\\u00e7\\u00e3o).</div>':'')+(d.mensagem?'<div class=\"ptd-s\">Mensagem: '"),
    ("'<button type=\"button\" class=\"btn mini\" id=\"ptd_btn\" onclick=\"ptdSolicitar()\">'+rotulo+'</button>'}",
     "(PTD.d&&PTD.d.regra_mostrar_precos==='N'?'<div class=\"ptd-s\">Pelas Regras de cota\\u00e7\\u00e3o, o requisitante n\\u00e3o ver\\u00e1 os pre\\u00e7os das propostas.</div>':'')+"
     "'<button type=\"button\" class=\"btn mini\" id=\"ptd_btn\" onclick=\"ptdSolicitar()\">'+rotulo+'</button>'}"),
]
for a, b in _R:
    assert JS.count(a) == 1, "trecho do bloco v2 mudou: %r" % a[:60]
    JS = JS.replace(a, b)


def patch_status(h):
    assert "'em revisao tecnica'" not in h, "IAG-308 status ja aplicado"
    for a, b in ST:
        assert h.count(a) == 1, "trecho de status mudou (%d): %r" % (h.count(a), a[:70])
        h = h.replace(a, b)
    return h


def upgrade_dossie(h):
    assert MARCA3 not in h, "IAG-308 bloco v3 ja aplicado"
    assert h.count(V2.JS) == 1, "script v2 (IAG-309) nao encontrado"
    return h.replace(V2.JS, JS)
