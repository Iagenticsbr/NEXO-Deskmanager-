# -*- coding: utf-8 -*-
"""IAG-307: patch do PARSE_Page_Html da Central de Compradores (8784 / hmg 8545).
- aba/visao "parecer" (tela do requisitante: propostas, comentario geral e por fornecedor, anexos, devolver)
- bloco "Pareceres tecnicos aguardando voce" no topo de Minhas requisicoes
- NX_VIEW "parecer" ou "parecer:<RFQ>" abre direto a tela."""

MARCA = "<!-- IAG-307-PARECER -->"


def _rep(h, antes, depois):
    n = h.count(antes)
    assert n == 1, "trecho encontrado %d vezes (esperado 1): %r" % (n, antes[:80])
    return h.replace(antes, depois)


TAB_BTN = '<button class="tab" data-tab="parecer" onclick="tab(\'parecer\')">Parecer técnico</button>'

TB_HTML = (
    '<div id="tb_parecer" style="display:none">' + MARCA +
    '<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap"><h2 style="margin:0">Parecer técnico</h2>'
    '<div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn ghost mini" type="button" id="pt_voltar" style="display:none" onclick="ptVoltar()">Voltar para Minhas requisições</button>'
    '<button class="btn sec mini" type="button" onclick="ptCarregar()">Atualizar</button></div></div>'
    '<p class="sub">Compras pediu a sua avaliação técnica das propostas. Comente cada fornecedor, anexe laudos ou especificações e devolva com o seu parecer. O parecer orienta Compras, que continua responsável pela escolha.</p>'
    '<div id="pt_lista"><div class="spin">Carregando…</div></div><div id="pt_det"></div></div>'
)

CSS = r"""<style>
.pt-aviso{background:#EEF3FF;border:1px solid rgba(2,55,255,.18);border-radius:14px;padding:12px 14px;margin:4px 0 14px}
.pt-aviso b{display:block;margin-bottom:6px}
.pt-linha{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:6px 0;border-top:1px solid var(--line-soft)}
.pt-linha:first-of-type{border-top:0}
.pt-item{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
.pt-forn{border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:10px 0;background:#fff}
.pt-forn h4{font-size:14px;margin:0 0 4px}
.pt-kv{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);margin-bottom:8px}
.pt-kv b{color:var(--escuro);font-weight:600}
.pt-anx{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}
.pt-anx a,.pt-anx span{font-size:12px;background:var(--cinza);border-radius:999px;padding:3px 10px;color:var(--escuro);text-decoration:none}
.pt-up{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:6px;font-size:12px;color:var(--faint)}
.pt-res{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0}
.pt-res label{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:10px;padding:8px 12px;cursor:pointer;font-weight:500}
.pt-res input{width:auto}
.pt-msg{background:var(--cinza);border-radius:10px;padding:10px 12px;font-size:13px;margin:8px 0}
.pt-sec{margin-top:16px}
.pt-sec h3{font-size:14px;margin:0 0 6px}
.pt-det textarea{width:100%;min-height:70px}
.pt-chip{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600}
.pt-chip.ok{background:var(--oksf);color:var(--ok)}.pt-chip.warn{background:var(--warnsf);color:var(--warn)}.pt-chip.err{background:var(--errsf);color:var(--err)}.pt-chip.pend{background:#EEF3FF;color:var(--vibrante)}
</style>"""

JS = r"""<script>
/* IAG-307 parecer tecnico do requisitante */
var PT={lista:[],det:null,alvo:'',voltar:false,ocupado:false};
(function(){var v=String(window.NX_VIEW||'');if(v.indexOf('parecer:')===0)PT.alvo=v.slice(8)})();
function ptA(s){return esc(s).replace(/"/g,'&quot;')}
function ptUrl(u){u=String(u||'');return /^https:\/\//i.test(u)?u:'#'}
function ptRes(r){return r==='aprovado'?'Aprovado':(r==='aprovado_ressalvas'?'Aprovado com ressalvas':(r==='reprovado'?'Reprovado':''))}
function ptChip(st,r){if(st==='pendente')return '<span class="pt-chip pend">Aguardando seu parecer</span>';var c=r==='aprovado'?'ok':(r==='reprovado'?'err':'warn');return '<span class="pt-chip '+c+'">'+esc(ptRes(r)||'Devolvido')+'</span>'}
function ptMoeda(v,m){var n=Number(String(v==null?'':v).replace(',','.'));if(isNaN(n))return esc(v);try{return n.toLocaleString('pt-BR',{style:'currency',currency:m||'BRL'})}catch(e){return 'R$ '+n.toFixed(2)}}
async function ptListar(){var r=await api({acao:'ParecerTecnico',op:'listar'});if(r.ok!=='S')return {erro:r.erro||'N\u00e3o foi poss\u00edvel carregar.'};var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}return d}
async function ptResumoMinhas(){var box=el('mq_parecer');if(!box)return;var d=await ptListar();var p=(d.pareceres||[]).filter(function(x){return x.status==='pendente'});
if(!p.length){box.innerHTML='';return}
box.innerHTML='<div class="pt-aviso"><b>'+(p.length===1?'1 parecer t\u00e9cnico aguardando voc\u00ea':p.length+' pareceres t\u00e9cnicos aguardando voc\u00ea')+'</b>'+p.map(function(x){return '<div class="pt-linha"><span>'+esc(x.rfq)+' \u00b7 '+esc(x.item||'')+' \u00b7 pedido por '+esc(x.solicitado_por||'Compras')+'</span><button class="btn mini" type="button" data-pt-ir="'+ptA(x.rfq)+'">Abrir parecer</button></div>'}).join('')+'</div>'}
function ptIr(rfq){PT.alvo=rfq||'';PT.voltar=(String(window.NX_VIEW||'')==='minhas');tab('parecer');var tb=document.querySelector('.topbar b');if(tb)tb.textContent='Parecer t\u00e9cnico';var b=el('pt_voltar');if(b)b.style.display=PT.voltar?'':'none'}
function ptVoltar(){PT.alvo='';tab('minhas');var tb=document.querySelector('.topbar b');if(tb)tb.textContent='Minhas requisi\u00e7\u00f5es'}
async function ptCarregar(){var box=el('pt_lista');box.innerHTML='<div class="spin">Carregando\u2026</div>';var d=await ptListar();
if(d.erro){box.innerHTML='<div class="empty">'+esc(d.erro)+'</div>';el('pt_det').innerHTML='';return}
PT.lista=d.pareceres||[];
if(!PT.lista.length){box.innerHTML='<div class="empty">Nenhum parecer t\u00e9cnico pedido para voc\u00ea.</div>';el('pt_det').innerHTML='';return}
box.innerHTML=PT.lista.map(function(x){return '<div class="mq-card"><div class="pt-item"><div><h3>'+esc(x.rfq)+'</h3><div class="mq-sub">'+esc(x.item||'')+' \u00b7 pedido por '+esc(x.solicitado_por||'Compras')+' em '+esc(x.solicitado_em||'')+(x.devolvido_em?' \u00b7 devolvido em '+esc(x.devolvido_em):'')+'</div></div><div style="display:flex;gap:8px;align-items:center">'+ptChip(x.status,x.resultado)+'<button class="btn '+(x.status==='pendente'?'':'ghost ')+'mini" type="button" data-pt-abrir="'+ptA(x.rfq)+'">'+(x.status==='pendente'?'Responder':'Ver')+'</button></div></div></div>'}).join('');
var alvo=PT.alvo||((PT.lista.filter(function(x){return x.status==='pendente'})[0]||{}).rfq)||'';if(alvo)ptAbrir(alvo);else el('pt_det').innerHTML=''}
async function ptAbrir(rfq){var box=el('pt_det');box.innerHTML='<div class="spin">Abrindo o parecer\u2026</div>';var r=await api({acao:'ParecerTecnico',op:'abrir',chaveRFQ:rfq});
if(r.ok!=='S'){box.innerHTML='<div class="empty">'+esc(r.erro||'N\u00e3o foi poss\u00edvel abrir.')+'</div>';return}
try{PT.det=JSON.parse(r.dados_json||'{}')}catch(e){PT.det=null}if(!PT.det){box.innerHTML='<div class="empty">Resposta inv\u00e1lida.</div>';return}PT.alvo=rfq;ptRender();try{box.scrollIntoView({behavior:'smooth',block:'start'})}catch(e){}}
function ptAnexosHtml(alvo){var L=(PT.det.anexos||[]).filter(function(a){return a.alvo===alvo});if(!L.length)return '<span>Nenhum anexo</span>';return L.map(function(a){return '<a href="'+ptA(ptUrl(a.url))+'" target="_blank" rel="noopener">\ud83d\udcce '+esc(a.nome)+'</a>'}).join('')}
function ptUpHtml(alvo,ro,rot){if(ro)return '';return '<div class="pt-up"><input type="file" id="pt_f_'+alvo+'" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.xls,.xlsx,.txt,.csv" style="max-width:260px"><button class="btn ghost mini" type="button" data-pt-anexar="'+alvo+'">'+rot+'</button><span>at\u00e9 3 MB</span></div>'}
function ptRender(){var d=PT.det,q=d.rfq||{},p=d.parecer||{},ro=p.status!=='pendente',box=el('pt_det');var forn=p.forn||{};
var h='<div class="mq-card pt-det" style="margin-top:14px"><div class="pt-item"><div><h3>'+esc(q.rfq)+' \u00b7 '+esc(q.item||'')+'</h3><div class="mq-sub">RC '+esc(q.rc||'')+(q.qtd?' \u00b7 '+esc(q.qtd)+' '+esc(q.unidade||''):'')+(q.categoria?' \u00b7 '+esc(q.categoria):'')+' \u00b7 pedido por '+esc(p.solicitado_por||'Compras')+' em '+esc(p.solicitado_em||'')+'</div></div>'+ptChip(p.status,p.resultado)+'</div>';
if(p.mensagem)h+='<div class="pt-msg"><b>Mensagem de Compras:</b> '+esc(p.mensagem)+'</div>';
if(ro)h+='<div class="pt-msg">Parecer devolvido para Compras em '+esc(p.devolvido_em||'')+'. Somente leitura.</div>';
h+='<div class="pt-sec"><h3>Propostas</h3>';
var props=d.propostas||[];if(!props.length)h+='<div class="empty">Nenhuma proposta nesta cota\u00e7\u00e3o.</div>';
props.forEach(function(x){var c=(forn[x.chave]||{}).comentario||'';
h+='<div class="pt-forn"><h4>'+esc(x.fornecedor||'Fornecedor')+'</h4><div class="pt-kv"><span>Pre\u00e7o <b>'+ptMoeda(x.preco,x.moeda)+'</b></span>'+(x.prazo?'<span>Prazo <b>'+esc(x.prazo)+'</b></span>':'')+(x.condicao?'<span>Condi\u00e7\u00e3o <b>'+esc(x.condicao)+'</b></span>':'')+(x.status?'<span>'+esc(x.status)+'</span>':'')+'</div>'+
(x.obs?'<div class="mq-sub" style="margin-bottom:6px">'+esc(x.obs)+'</div>':'')+
((x.anexos||[]).length?'<div class="pt-anx">'+x.anexos.map(function(a){return '<a href="'+ptA(ptUrl(a.url))+'" target="_blank" rel="noopener">Proposta: '+esc(a.nome)+'</a>'}).join('')+'</div>':'')+
'<label for="pt_c_'+x.chave+'">Seu coment\u00e1rio sobre este fornecedor</label><textarea id="pt_c_'+x.chave+'" maxlength="2000" rows="3"'+(ro?' readonly':'')+' placeholder="Atende \u00e0 especifica\u00e7\u00e3o? Algum risco t\u00e9cnico?">'+esc(c)+'</textarea>'+
'<div class="pt-anx" id="pt_a_'+x.chave+'">'+ptAnexosHtml(x.chave)+'</div>'+ptUpHtml(x.chave,ro,'Anexar laudo')+'</div>'});
h+='</div><div class="pt-sec"><h3>Coment\u00e1rio geral</h3><textarea id="pt_geral" maxlength="4000" rows="4"'+(ro?' readonly':'')+' placeholder="Resumo da sua avalia\u00e7\u00e3o. Obrigat\u00f3rio para Aprovado com ressalvas e Reprovado.">'+esc(p.geral||'')+'</textarea>'+
'<div class="pt-anx" id="pt_a_GERAL">'+ptAnexosHtml('GERAL')+'</div>'+ptUpHtml('GERAL',ro,'Anexar especifica\u00e7\u00e3o')+'</div>';
h+='<div class="pt-sec"><h3>Seu parecer</h3><div class="pt-res">'+['aprovado','aprovado_ressalvas','reprovado'].map(function(k){return '<label><input type="radio" name="pt_res" value="'+k+'"'+(p.resultado===k?' checked':'')+(ro?' disabled':'')+'> '+ptRes(k)+'</label>'}).join('')+'</div></div>';
if(!ro)h+='<div class="acao-bar" style="margin-top:12px"><button class="btn ghost mini" type="button" id="pt_salvar" onclick="ptSalvar()">Salvar rascunho</button> <button class="btn mini" type="button" id="pt_devolver" onclick="ptDevolver()">Devolver para Compras</button><span class="mq-sub" id="pt_salvo"></span></div>';
if((d.historico||[]).length)h+='<div class="pt-sec"><h3>Pareceres anteriores</h3>'+d.historico.map(function(x){return '<div class="mq-sub">Ciclo '+esc(x.ciclo)+': '+esc(x.resultado_txt||'')+' em '+esc(x.devolvido_em||'')+(x.geral?' \u00b7 '+esc(x.geral):'')+'</div>'}).join('')+'</div>';
h+='</div>';box.innerHTML=h}
function ptColetar(){var f={};(PT.det.propostas||[]).forEach(function(x){var t=el('pt_c_'+x.chave);var v=t?(t.value||'').trim():'';if(v)f[x.chave]={comentario:v}});var rs=document.querySelector('input[name="pt_res"]:checked');return {geral:((el('pt_geral')||{}).value||'').trim(),forn:f,resultado:rs?rs.value:''}}
async function ptSalvar(){if(PT.ocupado)return;var c=ptColetar();PT.ocupado=true;var b=el('pt_salvar');if(b)b.disabled=true;var r=await api({acao:'ParecerTecnico',op:'salvar',chaveRFQ:PT.alvo,geral:c.geral,forn:c.forn});PT.ocupado=false;if(b)b.disabled=false;
if(r.ok==='S'){var s=el('pt_salvo');if(s)s.textContent='Rascunho salvo \u00e0s '+new Date().toLocaleTimeString('pt-BR');toast('Rascunho salvo.')}else{toast(r.erro||'Falha ao salvar.',true)}}
async function ptDevolver(){if(PT.ocupado)return;var c=ptColetar();if(!c.resultado){toast('Escolha o parecer: Aprovado, Aprovado com ressalvas ou Reprovado.',true);return}
if(c.resultado!=='aprovado'&&!c.geral){toast('Explique no coment\u00e1rio geral o motivo das ressalvas ou da reprova\u00e7\u00e3o.',true);var g=el('pt_geral');if(g)g.focus();return}
if(!confirm('Devolver para Compras com o parecer "'+ptRes(c.resultado)+'"? Depois de devolvido, o parecer n\u00e3o pode mais ser alterado.'))return;
PT.ocupado=true;var b=el('pt_devolver');if(b){b.disabled=true;b.textContent='Enviando\u2026'}
var r=await api({acao:'ParecerTecnico',op:'devolver',chaveRFQ:PT.alvo,geral:c.geral,forn:c.forn,resultado:c.resultado});PT.ocupado=false;
if(r.ok==='S'){var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}toast('Parecer devolvido para Compras.'+(d.notificacao==='email'?' Compras foi avisada por e-mail.':''));ptCarregar();ptResumoMinhas()}
else{if(b){b.disabled=false;b.textContent='Devolver para Compras'}toast(r.erro||'Falha ao devolver.',true)}}
function ptAnexar(alvo){var inp=el('pt_f_'+alvo);var f=inp&&inp.files&&inp.files[0];if(!f){toast('Escolha um arquivo.',true);return}
var ext=(f.name.split('.').pop()||'').toLowerCase();if(['pdf','png','jpg','jpeg','doc','docx','xls','xlsx','txt','csv'].indexOf(ext)<0){toast('Tipo de arquivo n\u00e3o aceito.',true);return}
if(f.size>3*1024*1024){toast('O arquivo passa de 3 MB.',true);return}
var rd=new FileReader();rd.onload=async function(){var box=el('pt_a_'+alvo);if(box)box.innerHTML='<span>Enviando '+esc(f.name)+'\u2026</span>';
var r=await api({acao:'ParecerTecnico',op:'anexar',chaveRFQ:PT.alvo,alvo:alvo,nome:f.name,tipo:f.type||'',base64:String(rd.result||'')});
if(r.ok==='S'){var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}PT.det.anexos=d.anexos||PT.det.anexos;inp.value='';toast('Anexo enviado.')}else{toast(r.erro||'Falha ao anexar.',true)}
(PT.det.propostas||[]).map(function(x){return x.chave}).concat(['GERAL']).forEach(function(k){var bx=el('pt_a_'+k);if(bx)bx.innerHTML=ptAnexosHtml(k)})};rd.readAsDataURL(f)}
document.addEventListener('click',function(e){var t=e.target&&e.target.closest?e.target.closest('[data-pt-ir],[data-pt-abrir],[data-pt-anexar]'):null;if(!t)return;
if(t.hasAttribute('data-pt-ir'))ptIr(t.getAttribute('data-pt-ir'));else if(t.hasAttribute('data-pt-abrir'))ptAbrir(t.getAttribute('data-pt-abrir'));else ptAnexar(t.getAttribute('data-pt-anexar'))});
</script>"""


def patch(h):
    assert MARCA not in h, "IAG-307 ja aplicado neste HTML"
    h = _rep(h, '<button class="tab" data-tab="aprovacoes"', TAB_BTN + '<button class="tab" data-tab="aprovacoes"')
    h = _rep(h, '<div id="mq_lista">', '<div id="mq_parecer"></div><div id="mq_lista">')
    h = _rep(h, '</div><div id="tb_destravar" style="display:none">', '</div>' + TB_HTML + '<div id="tb_destravar" style="display:none">')
    h = _rep(h, "'ausencia','destravar','cfg_alcada'].forEach(function(x){el('tb_'+x)", "'ausencia','destravar','cfg_alcada','parecer'].forEach(function(x){el('tb_'+x)")
    h = _rep(h, "if(t==='cfg_alcada')carregarAlcada();}", "if(t==='cfg_alcada')carregarAlcada();if(t==='parecer')ptCarregar();}")
    h = _rep(h, "destravar:['destravar'],cfg_alcada:['cfg_alcada']};", "destravar:['destravar'],cfg_alcada:['cfg_alcada'],parecer:['parecer']};")
    h = _rep(h, "cfg_alcada:'Alçada de compra'};", "cfg_alcada:'Alçada de compra',parecer:'Parecer técnico'};")
    h = _rep(h, "var v=VIEWS[NXV];if(!v)return;", "var _nv=String(NXV||'').split(':')[0];var v=VIEWS[_nv];if(!v)return;")
    h = _rep(h, "if(tb)tb.textContent=TIT[NXV];", "if(tb)tb.textContent=TIT[_nv];")
    h = _rep(h, "async function carregarMinhas(){\nvar box=el('mq_lista');", "async function carregarMinhas(){\nptResumoMinhas();var box=el('mq_lista');")
    h = _rep(h, "if(NXV==='minhas'){aplicarView()}else{boot();aplicarView()}", "if(NXV==='minhas'||String(NXV).indexOf('parecer')===0){aplicarView()}else{boot();aplicarView()}")
    h = _rep(h, "</script>\n</body>", "</script>\n" + CSS + "\n" + JS + "\n</body>")
    return h
