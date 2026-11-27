"""IAG-176 FRONT (8784): (1) nova view 'cfg_alcada' (Alcada de compra) com editor de faixas (master);
(2) secao 'Selecoes para aprovar' dentro da aba Minhas aprovacoes (reuso). Patch cirurgico no PARSE_Page_Html.
"""
import sys
from dm_deploy import patch_block

APPLY = "--apply" in sys.argv


def fn(html):
    # 1) tab button novo (apos a tab 'centros')
    anc_tab = '<button class="tab" data-tab="centros" onclick="tab(\'centros\')">Centros de custo</button>'
    assert anc_tab in html, "tab centros nao encontrada"
    html = html.replace(anc_tab, anc_tab + '<button class="tab" data-tab="cfg_alcada" onclick="tab(\'cfg_alcada\')">Alçada de compra</button>', 1)

    # 2) container tb_cfg_alcada (apos o fechamento do tb_centros)
    anc_cc = '<div id="cc_lista" class="tw"></div></div>\n</div>'
    assert anc_cc in html, "fim do tb_centros nao encontrado"
    bloco_cfg = ('<div id="cc_lista" class="tw"></div></div>'
      '<div id="tb_cfg_alcada" style="display:none">'
      '<h2>Alçada de compra (aprovação da seleção)</h2>'
      '<p class="sub">Defina as faixas por valor. Ao concluir a seleção de vencedores, o sistema calcula o total e sugere o aprovador da faixa; a RFQ só avança (OC e e-mails) depois da aprovação. Uma faixa pode apontar para um aprovador específico ou para um papel.</p>'
      '<div id="al_lista"></div>'
      '<button type="button" class="btn ghost mini" style="margin-top:8px" onclick="alAddFaixa()">+ Adicionar faixa</button>'
      '<div class="acao-bar"><button class="btn" type="button" onclick="salvarAlcada()">Salvar faixas</button></div>'
      '</div>\n</div>')
    html = html.replace(anc_cc, bloco_cfg, 1)

    # 3) secao 'Selecoes para aprovar' no topo da aba aprovacoes (antes de ap_lista_pendentes)
    anc_ap = '<div id="ap_lista_pendentes"></div>'
    assert anc_ap in html, "ap_lista_pendentes nao encontrado"
    sel_box = ('<h2 style="font-size:14px;margin-top:4px">Seleções para aprovar</h2>'
      '<p class="sub">Seleções de vencedores de RFQ que dependem da sua aprovação por alçada de valor.</p>'
      '<div id="sel_lista_aprovar"></div>'
      '<h2 style="margin-top:20px;font-size:14px">RCs pendentes (aprovador indicado)</h2>'
      '<div id="ap_lista_pendentes"></div>')
    html = html.replace(anc_ap, sel_box, 1)

    # 4) VIEWS/TIT entries
    anc_views = "centros:['centros'],ausencia:['ausencia'],destravar:['destravar']};"
    assert anc_views in html
    html = html.replace(anc_views, "centros:['centros'],ausencia:['ausencia'],destravar:['destravar'],cfg_alcada:['cfg_alcada']};", 1)
    anc_tit = "destravar:'Destravar RCs'};"
    assert anc_tit in html
    html = html.replace(anc_tit, "destravar:'Destravar RCs',cfg_alcada:'Alçada de compra'};", 1)

    # 5) tab() dispatch: adiciona cfg_alcada na lista de containers + carregar ao entrar; aprovacoes tbm carrega selecoes
    anc_disp = "'centros','ausencia','destravar'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});"
    assert anc_disp in html
    html = html.replace(anc_disp, "'centros','ausencia','destravar','cfg_alcada'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});", 1)
    anc_centros_call = "if(t==='centros')carregarCentros();}"
    assert anc_centros_call in html
    html = html.replace(anc_centros_call, "if(t==='centros')carregarCentros();if(t==='cfg_alcada')carregarAlcada();}", 1)

    # 6) onEntrarAbaAprovacoes tambem carrega as selecoes
    anc_entrar = "if(sel && sel.value) carregarPendenciasAprovador();\n}"
    assert anc_entrar in html, "onEntrarAbaAprovacoes nao encontrado"
    html = html.replace(anc_entrar, "if(sel && sel.value) carregarPendenciasAprovador();\ncarregarSelecoesAprovar();\n}", 1)

    # 7) JS (faixas + selecoes para aprovar) injetado antes do init final
    anc_init = "if(NXV==='minhas'){aplicarView()}else{boot();aplicarView()}"
    assert anc_init in html
    js = (
      "var AL_FAIXAS=[],AL_APROVADORES=[];\n"
      "async function carregarAlcada(){var box=el('al_lista');box.innerHTML='<div class=\"spin\">Carregando…</div>';"
      "var r=await api({acao:'ListarAlcadaCompra'});"
      "if(r.ok!=='S'){box.innerHTML='<div class=\"empty\">'+esc(r.erro||'Erro.')+'</div>';return}"
      "try{AL_FAIXAS=JSON.parse(r.faixas_json||'[]')}catch(e){AL_FAIXAS=[]}"
      "try{AL_APROVADORES=JSON.parse(r.aprovadores_json||'[]')}catch(e){AL_APROVADORES=[]}"
      "renderAlcada()}\n"
      "function alOpcoesAprov(sel){return '<option value=\"\">— selecione —</option>'+AL_APROVADORES.map(function(a){return '<option value=\"'+esc(a.email)+'\" '+((sel||'').toLowerCase()===String(a.email).toLowerCase()?'selected':'')+'>'+esc(a.nome)+' ('+esc(a.email)+')</option>'}).join('')}\n"
      "function renderAlcada(){var box=el('al_lista');if(!AL_FAIXAS.length){box.innerHTML='<div class=\"empty\">Nenhuma faixa configurada. Sem faixas, a seleção segue sem aprovação por valor.</div>';return}"
      "box.innerHTML='<table class=\"fo-tb\"><thead><tr><th>Empresa (opcional)</th><th>De (R$)</th><th>Até (R$, vazio = sem teto)</th><th>Aprovador</th><th>Papel (opcional)</th><th></th></tr></thead><tbody>'+AL_FAIXAS.map(function(f,i){"
      "return '<tr>'+"
      "'<td><input type=\"text\" value=\"'+esc(f.empresa||'')+'\" oninput=\"AL_FAIXAS['+i+'].empresa=this.value\"></td>'+"
      "'<td><input type=\"text\" value=\"'+esc(f.min!=null?f.min:0)+'\" oninput=\"AL_FAIXAS['+i+'].min=this.value\" style=\"max-width:120px\"></td>'+"
      "'<td><input type=\"text\" value=\"'+esc(f.max!=null?f.max:'')+'\" oninput=\"AL_FAIXAS['+i+'].max=this.value\" style=\"max-width:120px\"></td>'+"
      "'<td><select onchange=\"var o=this.options[this.selectedIndex];AL_FAIXAS['+i+'].aprovador_email=this.value;AL_FAIXAS['+i+'].aprovador=o.getAttribute(\\'data-n\\')||o.text\">'+AL_APROVADORES.map(function(a){return '<option value=\"'+esc(a.email)+'\" data-n=\"'+esc(a.nome)+'\" '+((f.aprovador_email||'').toLowerCase()===String(a.email).toLowerCase()?'selected':'')+'>'+esc(a.nome)+'</option>'}).join('')+'<option value=\"\" '+(!f.aprovador_email?'selected':'')+'>— por papel —</option></select></td>'+"
      "'<td><select onchange=\"AL_FAIXAS['+i+'].papel=this.value\"><option value=\"\" '+(!f.papel?'selected':'')+'>—</option><option value=\"gestor\" '+(f.papel==='gestor'?'selected':'')+'>Gestor</option><option value=\"master\" '+(f.papel==='master'?'selected':'')+'>Diretor/Master</option></select></td>'+"
      "'<td><button class=\"btn ghost mini\" type=\"button\" onclick=\"AL_FAIXAS.splice('+i+',1);renderAlcada()\">&times;</button></td>'+"
      "'</tr>'}).join('')+'</tbody></table>'}\n"
      "function alAddFaixa(){AL_FAIXAS.push({empresa:'',min:0,max:'',aprovador:'',aprovador_email:'',papel:''});renderAlcada()}\n"
      "async function salvarAlcada(){var r=await api({acao:'SalvarAlcadaCompra',faixas:AL_FAIXAS});if(r.ok==='S'){toast('Faixas de alçada salvas ('+r.qtd+').');carregarAlcada()}else{toast(r.erro||'Falha ao salvar.',true)}}\n"
      "var SEL_APR=[];\n"
      "async function carregarSelecoesAprovar(){var box=el('sel_lista_aprovar');if(!box)return;box.innerHTML='<div class=\"spin\">Carregando…</div>';"
      "var r=await api({acao:'ListarSelecoesParaAprovar'});"
      "if(r.ok!=='S'){box.innerHTML='<div class=\"empty\">'+esc(r.erro||'Erro.')+'</div>';return}"
      "try{SEL_APR=JSON.parse(r.selecoes_json||'[]')}catch(e){SEL_APR=[]}renderSelAprovar()}\n"
      "function renderSelAprovar(){var box=el('sel_lista_aprovar');if(!SEL_APR.length){box.innerHTML='<div class=\"empty\">Nenhuma seleção aguardando sua aprovação.</div>';return}"
      "box.innerHTML=SEL_APR.map(function(p,i){var fx=p.faixa?('faixa '+(p.faixa.min!=null?('R$ '+p.faixa.min):'0')+(p.faixa.max!=null?(' a R$ '+p.faixa.max):' ou mais')):'';"
      "return '<div class=\"mq-card\"><div class=\"mq-top\"><div><h3>'+esc(p.pacote)+'</h3><div class=\"mq-sub\">Solicitada por '+esc(p.solicitante)+' · Total R$ '+esc(p.total)+(fx?(' · '+esc(fx)):'')+' · '+esc(p.solicitado_em)+'</div></div><span class=\"mq-chip pend\">Aguardando</span></div>'+"
      "'<div class=\"acao-bar\" style=\"margin-top:8px\"><button class=\"btn ok mini\" type=\"button\" onclick=\"decidirSel('+i+',\\'aprovar\\')\">Aprovar seleção</button> <button class=\"btn danger mini\" type=\"button\" onclick=\"el(\\'sel_rep_'+i+'\\').style.display=\\'block\\'\">Reprovar</button></div>'+"
      "'<div id=\"sel_rep_'+i+'\" style=\"display:none;margin-top:8px\"><input type=\"text\" id=\"sel_mot_'+i+'\" placeholder=\"Motivo da reprovação (obrigatório)\" style=\"margin-bottom:6px\"><button class=\"btn danger mini\" type=\"button\" onclick=\"decidirSel('+i+',\\'reprovar\\')\">Confirmar reprovação</button></div></div>'}).join('')}\n"
      "async function decidirSel(i,decisao){var p=SEL_APR[i];var motivo=decisao==='reprovar'?((el('sel_mot_'+i).value||'').trim()):'';if(decisao==='reprovar'&&!motivo){toast('Informe o motivo.',true);return}"
      "var r=await api({acao:'DecidirAprovacaoSelecao',chaveRFQ:p.pacote+'-01',pacote:p.pacote,decisao:decisao,motivo:motivo});"
      "if(r.ok==='S'){toast('Seleção '+(decisao==='aprovar'?'aprovada':'reprovada')+'.');carregarSelecoesAprovar()}else{toast(r.erro||'Falha.',true)}}\n"
    )
    html = html.replace(anc_init, js + anc_init, 1)
    return html


bk = patch_block("8784", "PARSE_Page_Html", fn, "iag176-front", apply=APPLY)
print("DONE" if APPLY else "DRY-RUN ok (use --apply)")
