# -*- coding: utf-8 -*-
"""R31 - RFQ Agent (8195 iagentics / 8531 hmg), bloco PARSE_Page_Html.
Pedido: o resumo de RC e de RFQ (antes abas "RC" e "RFQ" dentro do dossie) passa para o CABECALHO do dossie
e as duas abas deixam de existir. A navegacao Anterior/Proximo comeca em Fornecedores.
Nenhum dado some: Requisitante/Gestor/Compras continuam no d_meta, status no chip, RFQ no titulo;
o callout "Fluxo: ..." (texto de ajuda) sai, o stepper ja mostra o fluxo.
fn(html) -> html e puro (sem rede): usado pelo deploy e pelo teste local."""

# --- HTML ---
ABAS_DE = ('<button class="tab ativa" data-tab="rc" onclick="tab(\'rc\')">RC</button>\n'
           '<button class="tab" data-tab="rfq" onclick="tab(\'rfq\')">RFQ</button>\n'
           '<button class="tab" data-tab="forn" onclick="tab(\'forn\')">Fornecedores</button>')
ABAS_PARA = '<button class="tab ativa" data-tab="forn" onclick="tab(\'forn\')">Fornecedores</button>'

CORPOS_DE = ('<div class="tab-body" id="tb_rc"></div>\n'
             '<div class="tab-body" id="tb_rfq" style="display:none"></div>\n'
             '<div class="tab-body" id="tb_forn" style="display:none"></div>')
CORPOS_PARA = '<div class="tab-body" id="tb_forn"></div>'

STEPPER_DE = '<div class="stepper" id="d_stepper"></div>'
STEPPER_PARA = '<div class="d-resumo" id="d_resumo"></div>' + STEPPER_DE

CSS_DE = '</style>\n</head>'
CSS_PARA = ('.d-resumo{display:flex;gap:10px;flex-wrap:wrap;padding:14px 26px 0}.d-resumo:empty{display:none}'
            '.rs-bloco{flex:1 1 520px;background:var(--cinza);border-radius:var(--r-sm);padding:10px 14px;min-width:0}.rs-rfq{flex:0 1 300px}'
            '.rs-tit{font-size:10.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--faint);font-weight:700;margin-bottom:6px}'
            '.rs-tit b{color:var(--escuro);letter-spacing:0;text-transform:none;font-size:12.5px;margin-left:4px}'
            '.rs-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:6px 14px}'
            '.rs-i{display:flex;flex-direction:column;min-width:0}.rs-i.w{grid-column:span 2}'
            '.rs-i .rlbl{font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:var(--faint);font-weight:700}'
            '.rs-i .rval{font-size:13px;font-weight:600;color:var(--escuro);word-break:break-word}'
            '.rs-cod{font-weight:500;color:var(--mut);font-size:11.5px}'
            '.rs-rfq .rs-grid{grid-template-columns:repeat(3,minmax(0,1fr))}'
            '.rs-det{margin-top:8px;font-size:12.5px}.rs-det summary{cursor:pointer;color:var(--vibrante);font-weight:600}.rs-det p{margin-top:4px;overflow-wrap:anywhere}'
            '@media(max-width:720px){.d-resumo{padding:12px 16px 0}.rs-bloco,.rs-rfq{flex:1 1 100%}.rs-i.w{grid-column:1/-1}}'
            '</style>\n</head>')

# --- JS ---
ABRIR_DE = "el('d_status').textContent='…';['rc','rfq','forn','mapa','prop','oc','hist'].forEach("
ABRIR_PARA = "el('d_status').textContent='…';el('d_resumo').innerHTML='';['forn','mapa','prop','oc','hist'].forEach("
TAB_INI_DE = "<div class=\"spin\">Carregando…</div>'});tab('rc');"
TAB_INI_PARA = "<div class=\"spin\">Carregando…</div>'});tab('forn');"
ERRO_DE = "if(d.ok!=='S'){el('tb_rc').innerHTML="
ERRO_PARA = "if(d.ok!=='S'){el('d_resumo').innerHTML="
ORDEM_DE = "var ETAPAS_ORDEM=['rc','rfq','forn','mapa','prop','oc'];"
ORDEM_PARA = "var ETAPAS_ORDEM=['forn','mapa','prop','oc'];"
TABS_DE = "['rc','rfq','forn','mapa','prop','oc','hist','insights'].forEach(function(x){var elx=el('tb_'+x);"
TABS_PARA = "['forn','mapa','prop','oc','hist','insights'].forEach(function(x){var elx=el('tb_'+x);"

RENDER_INI = "el('tb_rc').innerHTML='<dl class=\"kv\">'+"
RENDER_FIM = "envie a OC ao ERP.</div>';\n"
RENDER_PARA = (
    "var _rv=function(l,v,w){return '<div class=\"rs-i'+(w?' w':'')+'\"><span class=\"rlbl\">'+l+'</span><span class=\"rval\">'+v+'</span></div>'};\n"
    "var _tx=function(x){return x&&String(x).trim()!=='0'?String(x):''};var _jus=_tx(q.justificativa),_obs=_tx(q.observacoes);\n"
    "el('d_resumo').innerHTML='<div class=\"rs-bloco\"><div class=\"rs-tit\">RC<b>'+esc(q.rc||'—')+'</b></div><div class=\"rs-grid\">'+\n"
    " _rv('Item',esc(q.item)+(q.codigo_item?' <span class=\"rs-cod\">'+esc(q.codigo_item)+'</span>':''),1)+\n"
    " _rv('Quantidade',esc(q.qtd)+(q.unidade?' '+esc(q.unidade):''))+\n"
    " _rv('Valor estimado ('+esc(q.moeda||'BRL')+')',fmoney(q.valor))+\n"
    " _rv('Categoria',esc(q.categoria||'—'))+\n"
    " _rv('Centro de custo',esc(q.centro_custo||'—'))+\n"
    " _rv('Solicitada em',fdate(q.data_solicitacao))+\n"
    " _rv('Necessário até',fdate(q.data_necessidade))+\n"
    " _rv('Pagamento',esc(q.condicao_pagamento||'—'))+\n"
    " _rv('Prazo de entrega',esc(q.prazo_entrega||'—'))+\n"
    " '</div>'+(_jus||_obs?'<details class=\"rs-det\"><summary>Justificativa e observações</summary>'+(_jus?'<p><b>Justificativa:</b> '+esc(_jus)+'</p>':'')+(_obs?'<p><b>Observações:</b> '+esc(_obs)+'</p>':'')+'</details>':'')+'</div>'+\n"
    " '<div class=\"rs-bloco rs-rfq\"><div class=\"rs-tit\">RFQ<b>'+esc(q.rfq)+'</b></div><div class=\"rs-grid\">'+\n"
    " _rv('Cotações mínimas',esc(q.num_cotacoes||'—'))+\n"
    " _rv('Convidados',DOS.fornecedores.length)+\n"
    " _rv('Propostas',DOS.propostas.length)+\n"
    " '</div></div>';\n")

MARCA = "<!-- R31-RESUMO-CABECALHO -->"


def _troca(html, de, para, nome):
    n = html.count(de)
    assert n == 1, "%s: esperado 1 ocorrencia, achei %d" % (nome, n)
    return html.replace(de, para, 1)


def fn(html):
    assert MARCA not in html, "R31 ja aplicado"
    html = _troca(html, ABAS_DE, ABAS_PARA, "abas RC/RFQ")
    html = _troca(html, CORPOS_DE, CORPOS_PARA, "corpos tb_rc/tb_rfq")
    html = _troca(html, STEPPER_DE, STEPPER_PARA, "stepper")
    html = _troca(html, CSS_DE, CSS_PARA, "css")
    html = _troca(html, ABRIR_DE, ABRIR_PARA, "abrirDossie lista")
    html = _troca(html, TAB_INI_DE, TAB_INI_PARA, "abrirDossie tab inicial")
    html = _troca(html, ERRO_DE, ERRO_PARA, "abrirDossie erro")
    html = _troca(html, ORDEM_DE, ORDEM_PARA, "ETAPAS_ORDEM")
    html = _troca(html, TABS_DE, TABS_PARA, "tab() corpos")
    assert html.count(RENDER_INI) == 1 and html.count(RENDER_FIM) == 1, "renderDossie: ancoras"
    i = html.index(RENDER_INI); j = html.index(RENDER_FIM, i) + len(RENDER_FIM)
    assert j - i < 4000, "renderDossie: trecho grande demais (%d)" % (j - i)
    html = html[:i] + RENDER_PARA + html[j:]
    html = html.replace('<div class="tabs">', '<div class="tabs">' + MARCA, 1)
    # nada pode continuar apontando para as abas removidas
    for resto in ("tb_rc", "tb_rfq", "tab('rc')", "tab('rfq')", 'data-tab="rc"', 'data-tab="rfq"', "\\'rc\\'", "\\'rfq\\'"):
        assert resto not in html, "sobrou referencia: %s" % resto
    return html


if __name__ == "__main__":
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from dm_deploy import node_check
    for nome in ("iagentics_8195", "hmg_8531"):
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r31_live", "%s__PARSE_Page_Html.txt" % nome)
        a = open(p, encoding="utf-8").read(); b = fn(a)
        out = p.replace("__PARSE_Page_Html.txt", "__PARSE_Page_Html_R31.html")
        open(out, "w", encoding="utf-8").write(b)
        print("%s: %d -> %d bytes (%+d), scripts node --check OK: %d" % (nome, len(a), len(b), len(b) - len(a), node_check(b, "r31_" + nome)))
