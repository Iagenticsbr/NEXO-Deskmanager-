# -*- coding: utf-8 -*-
"""IAG-43 (cards: data, dias em aberto colorido, criticidade, ordenacao) +
IAG-44 (lista/kanban, filtros status/comprador/categoria/periodo, KPIs, historico, tela cheia)
no PARSE_Page_Html do 8195. Mantem a classe .rfq-card e 1 card por RFQ (regress SHELL depende disso).
Uso: python b1_iag4344_front.py [--apply]
"""
import sys, json
from dm_deploy import pull, backup, put, node_check, bloco

# ---- 1) CSS novo (inserido antes do fechamento </style>) ----
CSS_OLD = "</style>"
CSS_NEW = (
".kpi-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:16px}"
".kpi{background:var(--white);border:1px solid var(--line);border-radius:var(--r-sm);padding:14px 16px;box-shadow:var(--shadow)}"
".kpi .kv-n{font-size:24px;font-weight:700;letter-spacing:-.02em;color:var(--escuro);font-variant-numeric:tabular-nums}"
".kpi .kv-l{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--faint);font-weight:700;margin-top:2px}"
".kpi.crit .kv-n{color:var(--err)}"
".toolbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:12px}"
".toolbar .seg{display:inline-flex;border:1px solid var(--line);border-radius:var(--r-sm);overflow:hidden}"
".toolbar .seg button{background:var(--white);border:0;padding:8px 14px;font-size:12.5px;font-weight:600;color:var(--mut);cursor:pointer;font-family:var(--font)}"
".toolbar .seg button.on{background:var(--vibrante);color:#fff}"
".toolbar .spacer{flex:1}"
".dias-badge{display:inline-flex;align-items:center;gap:4px;padding:2px 9px;border-radius:99px;font-size:11.5px;font-weight:700;font-variant-numeric:tabular-nums}"
".dias-badge.v{background:var(--oksf);color:var(--ok)}.dias-badge.a{background:var(--warnsf);color:var(--warn)}.dias-badge.r{background:var(--errsf);color:var(--err)}.dias-badge.n{background:var(--cinza);color:var(--faint)}"
".crit-badge{display:inline-flex;align-items:center;gap:4px;padding:2px 9px;border-radius:99px;font-size:11px;font-weight:700}"
".crit-badge.c3{background:var(--errsf);color:var(--err)}.crit-badge.c2{background:var(--warnsf);color:var(--warn)}.crit-badge.c1{background:var(--cinza);color:var(--mut)}.crit-badge.c0{background:var(--oksf);color:var(--ok)}"
".rfq-card .dt-req{font-size:11.5px;color:var(--faint);margin:6px 0 0}"
".rfq-card .linha-badges{display:flex;gap:7px;flex-wrap:wrap;margin-top:9px;align-items:center}"
".kanban{display:flex;gap:12px;overflow-x:auto;padding-bottom:8px}"
".kan-col{flex:0 0 268px;background:var(--cinza);border-radius:var(--r);padding:10px;min-height:80px}"
".kan-col h3{font-size:12px;font-weight:700;color:var(--mut);text-transform:uppercase;letter-spacing:.04em;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center}"
".kan-col h3 .n{background:var(--white);border-radius:99px;padding:1px 8px;font-size:11px;color:var(--faint)}"
".kan-col .rfq-card{margin-bottom:9px}.kan-col .rfq-card:last-child{margin-bottom:0}"
".fs-btn{margin-left:4px}"
"body.fs-rfq .topbar,body.fs-rfq #sec_rcs{display:none}"
"body.fs-rfq .wrap{max-width:100%;margin:0;padding:12px}"
".hist-wrap{margin-top:8px}"
"</style>"
)

# ---- 2) HTML da secao de cotacoes: KPIs + toolbar + filtros + containers ----
HTML_OLD = (
'<h2>Cotações (RFQs)</h2>\n'
'<p class="sub">Fonte: tables RFQ_Compras, RFQ_Fornecedores, RFQ_Propostas e OC_Compras — dados ao vivo.</p>\n'
'<div class="filtros">\n'
'<input id="f_busca" type="search" placeholder="Buscar por RFQ, RC, item ou solicitante…" oninput="renderLista()">\n'
'<select id="f_status" onchange="renderLista()"><option value="">Todos os status</option></select>\n'
'</div>\n'
'<div class="grid" id="lista_rfqs"></div>\n'
'<div class="empty" id="vazio_rfqs" style="display:none">Nenhuma RFQ encontrada.</div>'
)
HTML_NEW = (
'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h2 style="margin:0">Cotações (RFQs)</h2>'
'<button type="button" class="btn ghost mini fs-btn" onclick="toggleFullscreen()" id="fs_toggle" title="Tela cheia">&#9974; Tela cheia</button></div>'
'<p class="sub">Fonte: tables RFQ_Compras, RFQ_Fornecedores, RFQ_Propostas e OC_Compras — dados ao vivo.</p>'
'<div class="kpi-row" id="kpi_row"></div>'
'<div class="toolbar">'
'<div class="seg"><button type="button" id="vs_lista" class="on" onclick="setVista(\'lista\')">Lista</button>'
'<button type="button" id="vs_kanban" onclick="setVista(\'kanban\')">Kanban</button></div>'
'<label style="margin:0;font-weight:600;color:var(--mut);font-size:12px">Ordenar</label>'
'<select id="f_ordem" onchange="renderLista()" style="max-width:200px;padding:8px 10px;font-size:12.5px">'
'<option value="dias">Dias em aberto (maior primeiro)</option>'
'<option value="criticidade">Criticidade (maior primeiro)</option>'
'<option value="recentes">Mais recentes</option></select>'
'</div>'
'<div class="filtros">'
'<input id="f_busca" type="search" placeholder="Buscar por RFQ, RC, item ou solicitante…" oninput="renderLista()">'
'<select id="f_status" onchange="renderLista()"><option value="">Todos os status</option></select>'
'<select id="f_comprador" onchange="renderLista()"><option value="">Todos os compradores</option></select>'
'<select id="f_categoria" onchange="renderLista()"><option value="">Todas as categorias</option></select>'
'<select id="f_periodo" onchange="renderLista()"><option value="">Qualquer período</option>'
'<option value="7">Criadas nos últimos 7 dias</option><option value="30">Últimos 30 dias</option>'
'<option value="90">Últimos 90 dias</option></select>'
'</div>'
'<div class="grid" id="lista_rfqs"></div>'
'<div class="kanban" id="kanban_rfqs" style="display:none"></div>'
'<div class="empty" id="vazio_rfqs" style="display:none">Nenhuma RFQ encontrada.</div>'
'<div class="hist-wrap" id="sec_hist" style="margin-top:22px;padding-top:18px;border-top:1px solid var(--line)">'
'<h2 style="font-size:14px">Histórico de RFQs fechadas</h2>'
'<p class="sub">Cotações fechadas ou canceladas. Busque por item, fornecedor, RFQ, RC ou período.</p>'
'<div class="filtros"><input id="h_busca" type="search" placeholder="Buscar por item, fornecedor, RFQ ou RC…" oninput="renderHistFechadas()">'
'<select id="h_periodo" onchange="renderHistFechadas()"><option value="">Qualquer período</option>'
'<option value="30">Últimos 30 dias</option><option value="90">Últimos 90 dias</option><option value="365">Último ano</option></select></div>'
'<div class="grid" id="lista_hist"></div>'
'<div class="empty" id="vazio_hist" style="display:none">Nenhuma RFQ fechada encontrada.</div>'
'</div>'
)

# ---- 3) JS: substituir boot() e renderLista() e adicionar funcoes novas ----
# ancora: a definicao de renderLista inteira (do 'function renderLista(){' ate antes de 'async function gerarRFQ(')
JS_OLD_BOOT_FILTER = (
"renderAvisoFilaGestor();marcarTopbarAtualizado();var sel=el('f_status');var atual=sel.value;var sts={};D.rfqs.forEach(function(q){if(q.status)sts[q.status]=1});sel.innerHTML='<option value=\"\">Todos os status</option>'+Object.keys(sts).sort().map(function(s){return '<option>'+esc(s)+'</option>'}).join('');sel.value=atual;renderRcs();renderLista();}"
)
JS_NEW_BOOT_FILTER = (
"renderAvisoFilaGestor();marcarTopbarAtualizado();renderKpis();preencherFiltros();renderRcs();renderLista();renderHistFechadas();}"
"var STATUS_ORDEM=['rascunho','em setup','convites enviados','aguardando propostas','propostas preenchidas','em negociacao','em selecao','em aprovacao','fechada','cancelada'];"
"var STATUS_LBL={'rascunho':'Rascunho','em setup':'Em setup','convites enviados':'Convites enviados','aguardando propostas':'Aguardando propostas','propostas preenchidas':'Propostas preenchidas','em negociacao':'Em negociação','em selecao':'Em seleção','em aprovacao':'Em aprovação','fechada':'Fechada','cancelada':'Cancelada'};"
"var VISTA='lista';"
"function stLabel(s){return STATUS_LBL[s]||(s||'—')}"
"function renderKpis(){var k=(D.kpis||{});el('kpi_row').innerHTML="
"'<div class=\"kpi\"><div class=\"kv-n\">'+(k.abertas||0)+'</div><div class=\"kv-l\">RFQs abertas</div></div>'+"
"'<div class=\"kpi'+((k.itens_criticos||0)>0?' crit':'')+'\"><div class=\"kv-n\">'+(k.itens_criticos||0)+'</div><div class=\"kv-l\">Itens críticos</div></div>'+"
"'<div class=\"kpi\"><div class=\"kv-n\">'+(k.prazo_medio_dias||0)+'</div><div class=\"kv-l\">Prazo médio (dias)</div></div>'+"
"'<div class=\"kpi\"><div class=\"kv-n\">'+(k.total||0)+'</div><div class=\"kv-l\">Total de RFQs</div></div>';}"
"function preencherFiltros(){var ss=el('f_status'),a=ss.value;var vis={};D.rfqs.forEach(function(q){if(q.status_detalhado)vis[q.status_detalhado]=1});"
"ss.innerHTML='<option value=\"\">Todos os status</option>'+STATUS_ORDEM.filter(function(s){return vis[s]}).map(function(s){return '<option value=\"'+s+'\">'+esc(stLabel(s))+'</option>'}).join('');ss.value=a;"
"var cs=el('f_comprador'),ca=cs.value;var comp={};D.rfqs.forEach(function(q){if(q.solicitante)comp[q.solicitante]=1});cs.innerHTML='<option value=\"\">Todos os compradores</option>'+Object.keys(comp).sort().map(function(c){return '<option>'+esc(c)+'</option>'}).join('');cs.value=ca;"
"var gs=el('f_categoria'),ga=gs.value;var cat={};D.rfqs.forEach(function(q){if(q.categoria)cat[q.categoria]=1});gs.innerHTML='<option value=\"\">Todas as categorias</option>'+Object.keys(cat).sort().map(function(c){return '<option>'+esc(c)+'</option>'}).join('');gs.value=ga;}"
"function diasBadge(q){var d=q.dias_aberto;if(d==null)return '<span class=\"dias-badge n\" title=\"Sem data de criação da RFQ registrada\">&#8734; dias</span>';var cls=d<=5?'v':(d<=10?'a':'r');return '<span class=\"dias-badge '+cls+'\" title=\"Dias desde a criação da RFQ (RFQ_Compras, data de criação). Verde até 5, amarelo até 10, vermelho acima.\">'+d+(d===1?' dia':' dias')+' em aberto</span>';}"
"function critBadge(q){var n=Number(q.criticidade_nivel||0);if(!q.criticidade)return '';return '<span class=\"crit-badge c'+n+'\" title=\"Criticidade pela urgência da RC: '+esc(q.urgencia||q.criticidade)+'\">'+(n>=3?'&#9888; ':'')+esc(q.criticidade)+'</span>';}"
"function filtrarAbertas(){var b=(el('f_busca').value||'').toLowerCase(),fs=el('f_status').value,fc=el('f_comprador').value,fg=el('f_categoria').value,fp=el('f_periodo').value;"
"return D.rfqs.filter(function(q){if(!q.aberta)return false;if(fs&&q.status_detalhado!==fs)return false;if(fc&&q.solicitante!==fc)return false;if(fg&&q.categoria!==fg)return false;if(fp&&(q.dias_aberto==null||q.dias_aberto>Number(fp)))return false;if(b){var alvo=(q.rfq+' '+q.rc+' '+q.item+' '+q.solicitante).toLowerCase();if(alvo.indexOf(b)===-1)return false}return true;});}"
"function ordenar(lista){var o=el('f_ordem')?el('f_ordem').value:'dias';return lista.slice().sort(function(a,b){if(o==='criticidade'){var dc=(Number(b.criticidade_nivel||0))-(Number(a.criticidade_nivel||0));if(dc)return dc;return (b.dias_aberto||0)-(a.dias_aberto||0);}if(o==='recentes'){return String(b.data_criacao_rfq||'').localeCompare(String(a.data_criacao_rfq||''));}var dd=(b.dias_aberto==null?-1:b.dias_aberto)-(a.dias_aberto==null?-1:a.dias_aberto);if(dd)return dd;return (Number(b.criticidade_nivel||0))-(Number(a.criticidade_nivel||0));});}"
"function cardHtml(q){return '<div class=\"rfq-card\" onclick=\"abrirDossie(\\''+esc(q.rfq)+'\\')\"><div style=\"display:flex;gap:8px;align-items:center;flex-wrap:wrap\"><span class=\"code\">'+esc(q.rfq)+'</span>'+chipStatus(stLabel(q.status_detalhado))+(q.oc?chipStatus(q.oc_status||'OC'):'')+'</div><div class=\"item\" title=\"'+esc(q.item)+'\">'+esc(q.item)+'</div><div class=\"dt-req\">Criada em '+fdate(q.data_criacao_rfq)+'</div><div class=\"linha-badges\">'+diasBadge(q)+critBadge(q)+'</div><div class=\"meta\" style=\"margin-top:9px\"><span>Qtd '+esc(q.qtd)+'</span><span>'+fmoney(q.valor)+'</span><span class=\"badge-n\">Fornecedores '+q.respondidos+'/'+q.convidados+'</span><span class=\"badge-n\">Propostas '+q.propostas+'</span></div></div>';}"
"function setVista(v){VISTA=v;el('vs_lista').classList.toggle('on',v==='lista');el('vs_kanban').classList.toggle('on',v==='kanban');renderLista();}"
"function toggleFullscreen(){document.body.classList.toggle('fs-rfq');var on=document.body.classList.contains('fs-rfq');var b=el('fs_toggle');if(b)b.innerHTML=on?'&#10005; Sair da tela cheia':'&#9974; Tela cheia';}"
"function renderHistFechadas(){var b=(el('h_busca').value||'').toLowerCase(),fp=el('h_periodo').value;var box=el('lista_hist');var fechadas=D.rfqs.filter(function(q){return !q.aberta;}).filter(function(q){if(fp&&(q.dias_aberto==null||q.dias_aberto>Number(fp)))return false;if(b){var alvo=(q.rfq+' '+q.rc+' '+q.item+' '+q.solicitante+' '+(q.oc||'')).toLowerCase();if(alvo.indexOf(b)===-1)return false}return true;});el('vazio_hist').style.display=fechadas.length?'none':'block';box.innerHTML=fechadas.map(cardHtml).join('');}"
)

JS_OLD_RENDERLISTA = (
"function renderLista(){var b=(el('f_busca').value||'').toLowerCase(),fs=el('f_status').value;var lista=D.rfqs.filter(function(q){if(fs&&q.status!==fs)return false;if(b){var alvo=(q.rfq+' '+q.rc+' '+q.item+' '+q.solicitante).toLowerCase();if(alvo.indexOf(b)===-1)return false}return true;});el('vazio_rfqs').style.display=lista.length?'none':'block';el('vazio_rfqs').textContent=(D.filtro_aplicado?'Nenhuma cotação nas suas categorias. Se isso não é esperado, peça à Torre de Controle para vincular suas categorias.':'Nenhuma RFQ encontrada.');el('lista_rfqs').innerHTML=lista.map(function(q){return '<div class=\"rfq-card\" onclick=\"abrirDossie(\\''+esc(q.rfq)+'\\')\"><div style=\"display:flex;gap:8px;align-items:center;flex-wrap:wrap\"><span class=\"code\">'+esc(q.rfq)+'</span>'+chipStatus(q.status)+(q.oc?chipStatus(q.oc_status||'OC'):'')+'</div><div class=\"item\" title=\"'+esc(q.item)+'\">'+esc(q.item)+'</div><div class=\"meta\"><span>Qtd '+esc(q.qtd)+'</span><span>'+fmoney(q.valor)+'</span><span class=\"badge-n\">Fornecedores '+q.respondidos+'/'+q.convidados+'</span><span class=\"badge-n\">Propostas '+q.propostas+'</span></div></div>';}).join('');}"
)
JS_NEW_RENDERLISTA = (
"function renderLista(){var lista=ordenar(filtrarAbertas());var vazio=el('vazio_rfqs');vazio.textContent=(D.filtro_aplicado?'Nenhuma cotação nas suas categorias. Se isso não é esperado, peça à Torre de Controle para vincular suas categorias.':'Nenhuma RFQ aberta com estes filtros.');"
"var gridEl=el('lista_rfqs'),kanEl=el('kanban_rfqs');"
"if(VISTA==='kanban'){gridEl.style.display='none';kanEl.style.display='flex';vazio.style.display=lista.length?'none':'block';"
"kanEl.innerHTML=STATUS_ORDEM.filter(function(s){return s!=='cancelada';}).map(function(s){var ca=lista.filter(function(q){return q.status_detalhado===s;});return '<div class=\"kan-col\"><h3>'+esc(stLabel(s))+'<span class=\"n\">'+ca.length+'</span></h3>'+(ca.length?ca.map(cardHtml).join(''):'<div class=\"empty\" style=\"padding:14px\">—</div>')+'</div>';}).join('');}"
"else{kanEl.style.display='none';gridEl.style.display='grid';vazio.style.display=lista.length?'none':'block';gridEl.innerHTML=lista.map(cardHtml).join('');}}"
)


def main(apply):
    d, fluxo, token = pull("8195")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    by = {b["name"]: b for b in fluxo["config"]}
    h = by["PARSE_Page_Html"]["jsonata"]
    assert "renderKpis" not in h, "ja aplicado"
    assert h.count(CSS_OLD) >= 1, "sem </style>"
    # inserir CSS no primeiro </style>
    h = h.replace(CSS_OLD, CSS_NEW, 1)
    assert h.count(HTML_OLD) == 1, "ancora HTML_OLD (%d)" % h.count(HTML_OLD)
    h = h.replace(HTML_OLD, HTML_NEW, 1)
    assert h.count(JS_OLD_BOOT_FILTER) == 1, "ancora boot filter (%d)" % h.count(JS_OLD_BOOT_FILTER)
    h = h.replace(JS_OLD_BOOT_FILTER, JS_NEW_BOOT_FILTER, 1)
    assert h.count(JS_OLD_RENDERLISTA) == 1, "ancora renderLista (%d)" % h.count(JS_OLD_RENDERLISTA)
    h = h.replace(JS_OLD_RENDERLISTA, JS_NEW_RENDERLISTA, 1)
    node_check(h, "8195_iag4344")
    by["PARSE_Page_Html"]["jsonata"] = h
    difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
    assert difs == ["PARSE_Page_Html"], difs
    print("PARSE_Page_Html: %d -> %d bytes; node --check OK; so esse bloco mudou" % (len(orig["config"][[o["name"] for o in orig["config"]].index("PARSE_Page_Html")]["jsonata"]), len(h)))
    if not apply:
        return
    bk = backup("8195", d, "IAG-4344-FE-8195")
    n = put("8195", fluxo, token)
    d2, f2, _ = pull("8195", token)
    assert "renderKpis" in bloco(f2, "PARSE_Page_Html")["jsonata"], "verificacao pos-PUT falhou"
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
