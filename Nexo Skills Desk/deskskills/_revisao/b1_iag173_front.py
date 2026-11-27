# -*- coding: utf-8 -*-
"""IAG-173 front: aba Propostas ganha cards (KPIs), tabela de status por fornecedor,
botao 'Ver proposta' (modal com o que o fornecedor preencheu: cabecalho, linhas, anexos, versoes)
e botao de tela cheia do dossie. Mantem a aba de negociacao e historico de e-mails como esta.
Uso: python b1_iag173_front.py [--apply]
"""
import sys, json
from dm_deploy import pull, backup, put, node_check, bloco

# ---- CSS ----
CSS_OLD = "</style>"
CSS_NEW = (
".prop-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-bottom:14px}"
".prop-kpi{background:var(--cinza);border-radius:var(--r-sm);padding:12px 14px}"
".prop-kpi .n{font-size:21px;font-weight:700;color:var(--escuro);font-variant-numeric:tabular-nums}"
".prop-kpi .l{font-size:10.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--faint);font-weight:700;margin-top:2px}"
"table.stt{width:100%;border-collapse:collapse;font-size:13px;margin:10px 0 16px;background:var(--white);border:1px solid var(--line);border-radius:var(--r-sm);overflow:hidden}"
"table.stt th,table.stt td{padding:9px 12px;text-align:left;border-bottom:1px solid var(--line-soft)}"
"table.stt th{font-size:10.5px;text-transform:uppercase;color:var(--faint);letter-spacing:.05em;font-weight:700;background:var(--cinza)}"
"table.stt tr.incompleto td{background:var(--warnsf)}"
"table.stt tr:last-child td{border-bottom:0}"
".stt-wrap{overflow-x:auto;border-radius:var(--r-sm)}"
".vp-kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;font-size:13px;margin-top:4px}"
".vp-kv div{background:var(--cinza);border-radius:var(--r-sm);padding:10px 13px}"
".vp-kv dt{color:var(--faint);font-size:10.5px;text-transform:uppercase;letter-spacing:.06em;font-weight:600}"
".vp-kv dd{font-weight:600;margin-top:3px;word-break:break-word}"
".vp-sec{margin-top:16px}.vp-sec h3{font-size:13px;font-weight:700;margin-bottom:6px}"
"body.fs-dossie .overlay#ov_dossie{padding:0}"
"body.fs-dossie .overlay#ov_dossie .painel{max-width:100%;min-height:100vh;border-radius:0}"
"</style>"
)

# ---- 1) botao tela cheia no cabecalho do dossie (ao lado do Atualizar) ----
HEAD_OLD = '<button type="button" class="btn ghost mini" onclick="atualizarDossie()">Atualizar</button><span id="dossie_ultima_atualizacao" style="font-size:11px;color:var(--faint)"></span>'
HEAD_NEW = '<button type="button" class="btn ghost mini" onclick="atualizarDossie()">Atualizar</button><button type="button" class="btn ghost mini" id="fs_dossie_btn" onclick="toggleDossieFullscreen()" title="Tela cheia">&#9974; Tela cheia</button><span id="dossie_ultima_atualizacao" style="font-size:11px;color:var(--faint)"></span>'

# ---- 2) nova aba/modal "Ver proposta": overlay dedicado, apos o overlay do dossie fechar? Nao; adicionar overlay separado antes de </body> ----
BODY_OLD = "<div id=\"toast\"></div>"
VP_MODAL = (
'<div class="overlay" id="ov_verprop"><div class="painel" style="max-width:720px">'
'<div class="painel-head"><div><h2 id="vp_titulo">Proposta</h2><div class="meta" id="vp_sub"></div></div>'
'<button class="fechar" onclick="fechar(\'ov_verprop\')">×</button></div>'
'<div class="tab-body" id="vp_body"></div></div></div>'
'<div id="toast"></div>'
)

# ---- 3) renderProp: injetar KPIs + tabela de status antes de regrasBarHtml ----
RP_OLD = "el('tb_prop').innerHTML=regrasBarHtml()+acoes+mapaBox+lista;}"
RP_NEW = "el('tb_prop').innerHTML=propKpisHtml()+propStatusTabela()+regrasBarHtml()+acoes+mapaBox+lista;}"

# ---- 4) funcoes novas (inseridas logo apos a definicao de renderProp, antes de 'async function mapa(') ----
FN_OLD = "async function mapa(btn){btn.disabled=true;btn.textContent='Analisando propostas…';"
FN_NEW = (
"function _propDe(f){return DOS.propostas.filter(function(x){return String(x.chave_fornecedor)===String(f.chave)})[0]||null;}"
"function _completa(p){if(!p)return false;var pr=Number(String(p.preco||'0').replace(',','.'));return pr>0 && String(p.prazo||'').trim()!=='' && String(p.condicao||'').trim()!=='';}"
"function _estagio(f){var p=_propDe(f);if(!p)return {k:'convite',t:'Convite enviado',cls:'warn'};var st=(p.status||'').toLowerCase();if(st==='rascunho')return {k:'rascunho',t:'Rascunho',cls:'blue'};if(st==='vencedora')return {k:'venc',t:'Vencedora',cls:'ok'};if(_completa(p))return {k:'full',t:'Enviada 100%',cls:'ok'};return {k:'parcial',t:'Parcial',cls:'warn'};}"
"function propKpisHtml(){var fs=DOS.fornecedores||[];var conv=fs.length;var resp=0,parc=0;fs.forEach(function(f){var e=_estagio(f);if(e.k==='full'||e.k==='venc')resp++;else if(e.k==='parcial'||e.k==='rascunho')parc++;});"
"var dias='—';var dc=(DOS.fornecedores||[]).map(function(f){return f.data_convite}).filter(Boolean).sort()[0];if(dc){var m=String(dc).match(/(\\d{4})-(\\d{2})-(\\d{2})/);if(m){var d0=new Date(m[1]+'-'+m[2]+'-'+m[3]);var dd=Math.max(0,Math.floor((Date.now()-d0.getTime())/86400000));dias=dd+(dd===1?' dia':' dias');}}"
"var cotados=0;fs.forEach(function(f){var p=_propDe(f);if(p&&Number(String(p.preco||'0').replace(',','.'))>0)cotados++;});"
"return '<div class=\"prop-kpis\">'+"
"'<div class=\"prop-kpi\"><div class=\"n\">'+conv+'</div><div class=\"l\">Convidados</div></div>'+"
"'<div class=\"prop-kpi\"><div class=\"n\">'+resp+'</div><div class=\"l\">Responderam</div></div>'+"
"'<div class=\"prop-kpi\"><div class=\"n\">'+parc+'</div><div class=\"l\">Preenchimento parcial</div></div>'+"
"'<div class=\"prop-kpi\"><div class=\"n\">'+dias+'</div><div class=\"l\">Dias em aberto (1º convite)</div></div>'+"
"'<div class=\"prop-kpi\"><div class=\"n\">'+cotados+'/'+conv+'</div><div class=\"l\">Itens cotados × pedidos</div></div>'+"
"'</div>';}"
"function propStatusTabela(){var fs=DOS.fornecedores||[];if(!fs.length)return '';var linhas=fs.map(function(f){var p=_propDe(f);var e=_estagio(f);var inc=(e.k==='parcial'||e.k==='rascunho'||e.k==='convite');var itensTxt=p?(( _completa(p)?'1':'0')+' de 1'):'0 de 1';var btn=p?('<button type=\"button\" class=\"btn ghost mini\" onclick=\"verProposta(\\''+f.chave+'\\')\">Ver proposta</button>'):'<span class=\"sub\">—</span>';"
"return '<tr'+(inc?' class=\"incompleto\"':'')+'><td><b>'+esc(f.nome)+'</b></td><td><span class=\"chip '+e.cls+' mini\">'+esc(e.t)+'</span></td><td>Convite: '+fdate(f.data_convite)+(f.data_resposta?' &middot; Resposta: '+fdate(f.data_resposta):'')+'</td><td>'+itensTxt+'</td><td>'+btn+'</td></tr>';}).join('');"
"return '<div class=\"stt-wrap\"><table class=\"stt\"><tr><th>Fornecedor</th><th>Status</th><th>Convite / resposta</th><th>Itens</th><th></th></tr>'+linhas+'</table></div>';}"
"function verProposta(fChave){var f=(DOS.fornecedores||[]).filter(function(x){return String(x.chave)===String(fChave)})[0];if(!f){toast('Fornecedor não encontrado.',true);return}var p=_propDe(f);el('vp_titulo').textContent='Proposta de '+f.nome;el('vp_sub').innerHTML='<span>'+esc(DOS.rfq.rfq)+'</span><span>'+esc(DOS.rfq.item||'')+'</span>';"
"if(!p){el('vp_body').innerHTML='<div class=\"empty\">Este fornecedor ainda não enviou proposta. Convite enviado em '+fdate(f.data_convite)+'.</div>';abrir('ov_verprop');return}"
"var cab='<div class=\"vp-sec\"><h3>Cabeçalho</h3><dl class=\"vp-kv\"><div><dt>Status</dt><dd>'+esc(p.status||'—')+'</dd></div><div><dt>Enviada em</dt><dd>'+fdate(p.data)+'</dd></div><div><dt>Moeda</dt><dd>'+esc(p.moeda||'BRL')+'</dd></div><div><dt>Unidade cotada</dt><dd>'+esc(p.unidade||'—')+'</dd></div></dl></div>';"
"var lin='<div class=\"vp-sec\"><h3>Linhas da cotação</h3><dl class=\"vp-kv\"><div><dt>Preço</dt><dd>'+fmoney(p.preco)+'</dd></div>'+(p.preco_net?'<div><dt>Preço net (s/ impostos)</dt><dd>'+fmoney(p.preco_net)+'</dd></div>':'')+'<div><dt>Prazo de entrega</dt><dd>'+esc(p.prazo||'—')+' dias</dd></div><div><dt>Condição de pagamento</dt><dd>'+esc(p.condicao||'—')+'</dd></div></dl>'+(p.obs?'<p class=\"sub\" style=\"margin-top:8px\"><b>Observações do fornecedor:</b> '+esc(p.obs)+'</p>':'')+'</div>';"
"var ex='';var ks=p.campos_extras?Object.keys(p.campos_extras):[];if(ks.length){ex='<div class=\"vp-sec\"><h3>Campos adicionais</h3><dl class=\"vp-kv\">'+ks.map(function(k){return '<div><dt>'+esc(k)+'</dt><dd>'+esc(p.campos_extras[k]||'—')+'</dd></div>'}).join('')+'</dl></div>';}"
"var anx='';if(p.anexos&&p.anexos.length){anx='<div class=\"vp-sec\"><h3>Anexos</h3><div class=\"anx-list\">'+p.anexos.map(function(a){return '<a href=\"'+esc(a.url)+'\" target=\"_blank\" rel=\"noopener\" class=\"anx-item\">'+esc(a.nome)+'</a>'}).join('')+'</div>'+(p.texto_anexo?'<p class=\"sub\" style=\"margin-top:6px\"><b>Leitura do anexo (IA):</b> '+esc(p.texto_anexo)+'</p>':'')+'</div>';}"
"var vers='';if(p.versoes&&p.versoes.length){vers='<div class=\"vp-sec\"><h3>Versões anteriores ('+p.versoes.length+')</h3><ul class=\"tl mini\">'+p.versoes.slice().reverse().map(function(v){return '<li><span class=\"dt\">'+fdate(v.data)+'</span><br>'+fmoney(v.preco)+' &middot; '+esc(v.prazo||'—')+' dias &middot; '+esc(v.condicao||'—')+(v.obs?' &middot; '+esc(v.obs):'')+'</li>'}).join('')+'</ul></div>';}"
"el('vp_body').innerHTML=cab+lin+ex+anx+vers;abrir('ov_verprop');}"
"function toggleDossieFullscreen(){document.body.classList.toggle('fs-dossie');var on=document.body.classList.contains('fs-dossie');var b=el('fs_dossie_btn');if(b)b.innerHTML=on?'&#10005; Sair da tela cheia':'&#9974; Tela cheia';}"
"async function mapa(btn){btn.disabled=true;btn.textContent='Analisando propostas…';"
)


def main(apply):
    d, fluxo, token = pull("8195")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    by = {b["name"]: b for b in fluxo["config"]}
    h = by["PARSE_Page_Html"]["jsonata"]
    assert "propKpisHtml" not in h, "ja aplicado"
    assert h.count(CSS_OLD) >= 1
    h = h.replace(CSS_OLD, CSS_NEW, 1)
    assert h.count(HEAD_OLD) == 1, "ancora HEAD (%d)" % h.count(HEAD_OLD)
    h = h.replace(HEAD_OLD, HEAD_NEW, 1)
    assert h.count(BODY_OLD) == 1, "ancora BODY toast (%d)" % h.count(BODY_OLD)
    h = h.replace(BODY_OLD, VP_MODAL, 1)
    assert h.count(RP_OLD) == 1, "ancora renderProp innerHTML (%d)" % h.count(RP_OLD)
    h = h.replace(RP_OLD, RP_NEW, 1)
    assert h.count(FN_OLD) == 1, "ancora funcoes/mapa (%d)" % h.count(FN_OLD)
    h = h.replace(FN_OLD, FN_NEW, 1)
    node_check(h, "8195_iag173")
    by["PARSE_Page_Html"]["jsonata"] = h
    difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
    assert difs == ["PARSE_Page_Html"], difs
    print("PARSE_Page_Html: %d -> %d bytes; node --check OK; so esse bloco mudou" % (len(orig["config"][[o["name"] for o in orig["config"]].index("PARSE_Page_Html")]["jsonata"]), len(h)))
    if not apply:
        return
    bk = backup("8195", d, "IAG-173-FE-8195")
    n = put("8195", fluxo, token)
    d2, f2, _ = pull("8195", token)
    assert "propKpisHtml" in bloco(f2, "PARSE_Page_Html")["jsonata"], "verificacao pos-PUT falhou"
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
