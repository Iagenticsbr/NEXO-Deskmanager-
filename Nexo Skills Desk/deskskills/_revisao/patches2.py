
CSS_8195 = (
 ".painel-head>div:first-child{flex:1;min-width:0}.painel-head .meta{margin-top:6px;gap:6px 14px}"
 ".painel>.stepper{padding-top:14px}.painel>button.btn.mini{margin:10px 26px 0}"
 ".painel>.acao-bar{padding:14px 26px 0;margin:8px 0 0!important;border-top:1px solid var(--line)}"
 ".topbar{gap:10px 12px}.topbar .nxlogo{margin-right:4px}.topbar #nx_eu_sou{width:auto;min-width:170px}"
 ".topbar input[type=checkbox]{width:auto}"
 "@media(max-width:720px){.topbar{padding:10px 14px}.topbar b{flex:1 1 100%;margin-right:0}.wrap{padding:0 12px;margin:14px auto}.card{padding:16px}"
 ".overlay{padding:0}.painel{border-radius:0;min-height:100vh}.painel-head{padding:16px 16px 0}.stepper,.tabs{padding-left:16px;padding-right:16px}"
 ".tabs{overflow-x:auto;flex-wrap:nowrap}.tab{white-space:nowrap}.tab-body{padding:16px}.painel>button.btn.mini{margin:10px 16px 0}.painel>.acao-bar{padding:12px 16px 0}"
 ".step-line{width:12px;margin:0 3px}.filtros input{min-width:0}.topbar #nx_eu_sou{flex:1;min-width:0}}"
)

def patch_8195_v2(html):
    # 1) dossie: ids antigos (resumo) nao existem mais -> TypeError e modal vazio
    a = "['resumo','forn','prop','oc','hist'].forEach(function(t){el('tb_'+t).innerHTML='<div class=\"spin\">Carregando…</div>'});tab('resumo');"
    b = "['rc','rfq','forn','mapa','prop','oc','hist'].forEach(function(t){var x=el('tb_'+t);if(x)x.innerHTML='<div class=\"spin\">Carregando…</div>'});tab('rc');"
    assert html.count(a) == 1, "abrirDossie nao bate"
    html = html.replace(a, b)
    a = "if(d.ok!=='S'){el('tb_resumo').innerHTML='<div class=\"empty\">'+esc(d.erro||'Erro')+'</div>';return}DOS=JSON.parse(d.dossie_json);"
    assert html.count(a) == 1, "erro dossie nao bate"
    html = html.replace(a, "if(d.ok!=='S'){el('tb_rc').innerHTML='<div class=\"empty\">'+esc(d.erro||'Erro ao abrir a cotação')+'</div>';return}DOS=JSON.parse(d.dossie_json);")
    # 2) caracteres corrompidos
    a = "'Concluído':'Próximo ?'"
    assert html.count(a) == 1
    html = html.replace(a, "'Concluído':'Próximo \\u2192'")
    a = "var icone=e.done?'?':(i+1);"
    assert html.count(a) == 1
    html = html.replace(a, "var icone=e.done?'\\u2713':(i+1);")
    # 3) cabecalho sem emoji
    a = "'<span title=\"Requisitante\">&#128100; '+esc("
    assert html.count(a) == 1
    html = html.replace(a, "'<span title=\"Requisitante\">Requisitante: '+esc(")
    a = "'<span title=\"Aprovador gestor (RC)\">&#9989; '+esc("
    assert html.count(a) == 1
    html = html.replace(a, "'<span title=\"Aprovador gestor (RC)\">Gestor: '+esc(")
    a = "'<span title=\"Aprovador de compras\">&#128181; '+esc("
    assert html.count(a) == 1
    html = html.replace(a, "'<span title=\"Aprovador de compras\">Compras: '+esc(")
    # 4) CSS
    assert html.count("</style>") >= 1
    html = html.replace("</style>", CSS_8195 + "</style>", 1)
    return html
