# -*- coding: utf-8 -*-
"""IAG-307 v2: patch do PARSE_Page_Html da Central de Compradores (8784 / hmg 8545).
- aba/visao "parecer" (propostas, comentario geral e por fornecedor, anexos, devolver)
- v2: caixa de arquivo estilizada (clique ou arraste, envio automatico, varios arquivos), remover anexo,
  visual igual ao resto do Nexo (campos, cartoes, chips, resumo em blocos, parecer em cartoes coloridos)
- bloco "Pareceres tecnicos aguardando voce" no topo de Minhas requisicoes
patch(h) = instalacao nova; upgrade(h) = troca a v1 ja publicada pela v2."""
import front_8545_v1 as V1

MARCA = "<!-- IAG-307-PARECER -->"
MARCA2 = "/* IAG-307 v2 */"


def _rep(h, antes, depois):
    n = h.count(antes)
    assert n == 1, "trecho encontrado %d vezes (esperado 1): %r" % (n, antes[:80])
    return h.replace(antes, depois)


TAB_BTN = V1.TAB_BTN

TB_HTML = (
    '<div id="tb_parecer" style="display:none">' + MARCA +
    '<div class="pt-top"><div><h2 style="margin:0">Parecer técnico</h2>'
    '<p class="sub" style="margin:2px 0 0">Compras pediu a sua avaliação técnica das propostas. Comente cada fornecedor, anexe laudos ou especificações e devolva com o seu parecer.</p></div>'
    '<div class="pt-top-b"><button class="btn ghost mini" type="button" id="pt_voltar" style="display:none" onclick="ptVoltar()">&larr; Minhas requisições</button>'
    '<button class="btn sec mini" type="button" onclick="ptCarregar()">Atualizar</button></div></div>'
    '<div id="pt_lista"><div class="spin">Carregando…</div></div><div id="pt_det"></div></div>'
)

CSS = r"""<style>/* IAG-307 v2 */
#tb_parecer .pt-top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;margin-bottom:14px}
#tb_parecer .pt-top-b{display:flex;gap:8px;flex-wrap:wrap}
#tb_parecer textarea{width:100%;min-height:84px;padding:10px 13px;border:1px solid var(--line);border-radius:var(--r-sm);font-size:13.5px;font-family:var(--font);line-height:1.5;color:var(--escuro);background:var(--white);resize:vertical}
#tb_parecer textarea::placeholder{color:var(--faint)}
#tb_parecer textarea:focus,#tb_parecer .btn:focus-visible{outline:2px solid rgba(2,55,255,.22);outline-offset:1px;border-color:var(--vibrante)}
#tb_parecer textarea[readonly]{background:var(--cinza);color:var(--mut)}
#tb_parecer .pt-cnt{display:block;text-align:right;font-size:11px;color:var(--faint);margin-top:3px}
.pt-aviso{background:#EEF3FF;border:1px solid rgba(2,55,255,.16);border-radius:var(--r);padding:14px 16px;margin:4px 0 14px}
.pt-aviso>b{display:block;margin-bottom:4px;font-size:13.5px}
.pt-linha{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:8px 0;border-top:1px solid rgba(2,55,255,.1);font-size:13px}
.pt-aviso .pt-linha:first-of-type{border-top:0}
.pt-lista .mq-card{cursor:pointer;transition:border-color .15s,box-shadow .15s}
.pt-lista .mq-card:hover{border-color:var(--claro)}
.pt-lista .mq-card.sel{border-color:var(--vibrante);box-shadow:0 0 0 3px rgba(2,55,255,.08)}
.pt-chip{display:inline-flex;align-items:center;gap:5px;border-radius:99px;padding:3px 10px;font-size:11.5px;font-weight:700;white-space:nowrap}
.pt-chip.ok{background:var(--oksf);color:var(--ok)}.pt-chip.warn{background:var(--warnsf);color:var(--warn)}.pt-chip.err{background:var(--errsf);color:var(--err)}.pt-chip.pend{background:#EEF3FF;color:var(--vibrante)}.pt-chip.neu{background:var(--cinza);color:var(--mut)}
.pt-det{background:var(--white);border:1px solid var(--line);border-radius:var(--r);padding:20px 22px;margin-top:16px;box-shadow:var(--shadow)}
.pt-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.pt-head h3{font-size:16px;font-weight:600;margin:0 0 2px}
.pt-resumo{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:14px 0 4px}
.pt-ri{background:var(--cinza);border-radius:var(--r-sm);padding:9px 12px;min-width:0}
.pt-ri span{display:block;font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.pt-ri b{display:block;font-size:13.5px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pt-info{border-left:3px solid var(--vibrante);background:#F3F6FF;border-radius:0 var(--r-sm) var(--r-sm) 0;padding:11px 14px;margin:12px 0 0;font-size:13px}
.pt-info.ok{border-left-color:var(--ok);background:var(--oksf)}.pt-info.warn{border-left-color:var(--warn);background:var(--warnsf)}.pt-info.err{border-left-color:var(--err);background:var(--errsf)}
.pt-sec{margin-top:22px}
.pt-sec-t{display:flex;align-items:center;gap:8px;font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);margin-bottom:8px}
.pt-sec-t .n{background:var(--cinza);color:var(--mut);border-radius:99px;padding:1px 8px;letter-spacing:0}
.pt-forn{border:1px solid var(--line);border-radius:var(--r);padding:16px 18px;margin-bottom:12px;background:var(--white)}
.pt-forn-h{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap}
.pt-forn-n{font-size:14.5px;font-weight:600}
.pt-forn .pt-obs{font-size:12.5px;color:var(--mut);margin-top:8px}
.pt-forn label,.pt-sec>label{margin-top:14px}
.pt-pa{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}
.pt-pa a{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:600;color:var(--vibrante);background:#EEF3FF;border-radius:99px;padding:4px 10px;text-decoration:none}
.pt-sub-t{font-size:12px;color:var(--mut);font-weight:600;margin:14px 0 6px}
.pt-files{display:flex;flex-direction:column;gap:6px;margin-bottom:8px}
.pt-fc{display:flex;align-items:center;gap:10px;border:1px solid var(--line);border-radius:var(--r-sm);padding:8px 10px 8px 12px;background:var(--white);min-width:0}
.pt-fc .ic{flex-shrink:0;width:30px;height:30px;border-radius:8px;background:#EEF3FF;color:var(--vibrante);display:inline-flex;align-items:center;justify-content:center}
.pt-fc a{flex:1;min-width:0;font-size:13px;font-weight:600;color:var(--escuro);text-decoration:none;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pt-fc a:hover{color:var(--vibrante);text-decoration:underline}
.pt-fc .ext{font-size:10.5px;font-weight:700;color:var(--faint);text-transform:uppercase}
.pt-rm{flex-shrink:0;width:30px;height:30px;border:0;border-radius:8px;background:transparent;color:var(--faint);display:inline-flex;align-items:center;justify-content:center;cursor:pointer}
.pt-rm:hover{background:var(--errsf);color:var(--err)}
.pt-rm:disabled{opacity:.4;cursor:default}
.pt-none{font-size:12.5px;color:var(--faint)}
.pt-drop{position:relative;display:flex;align-items:center;gap:12px;margin:0;border:1.5px dashed rgba(2,55,255,.28);border-radius:var(--r-sm);background:#F7F9FF;padding:12px 14px;cursor:pointer;color:var(--mut);font-weight:500;transition:background .15s,border-color .15s}
.pt-drop:hover,.pt-drop.over{background:#EEF3FF;border-color:var(--vibrante)}
.pt-drop:focus-within{outline:2px solid rgba(2,55,255,.22);outline-offset:1px}
.pt-drop.busy{cursor:progress;opacity:.75}
#tb_parecer .pt-drop input{position:absolute;width:1px;height:1px;padding:0;margin:0;border:0;opacity:0;overflow:hidden}
.pt-drop .ic{flex-shrink:0;width:36px;height:36px;border-radius:10px;background:var(--white);border:1px solid rgba(2,55,255,.18);color:var(--vibrante);display:inline-flex;align-items:center;justify-content:center}
.pt-drop .tx{display:flex;flex-direction:column;min-width:0;font-size:13px;color:var(--escuro)}
.pt-drop .tx b{color:var(--vibrante);font-weight:600}
.pt-drop .tx small{font-size:11.5px;color:var(--faint);font-weight:500}
.pt-res{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.pt-res label{position:relative;display:flex;align-items:flex-start;gap:10px;margin:0;border:1.5px solid var(--line);border-radius:var(--r-sm);padding:12px 14px;cursor:pointer;color:var(--escuro);font-size:13.5px;font-weight:600;background:var(--white);transition:border-color .15s,background .15s}
.pt-res label small{display:block;font-size:11.5px;font-weight:500;color:var(--mut);margin-top:2px}
#tb_parecer .pt-res input{width:16px;height:16px;margin-top:2px;padding:0;accent-color:var(--vibrante);flex-shrink:0}
.pt-res label:hover{border-color:var(--claro)}
.pt-res label.on.ok{border-color:var(--ok);background:var(--oksf)}.pt-res label.on.warn{border-color:var(--warn);background:var(--warnsf)}.pt-res label.on.err{border-color:var(--err);background:var(--errsf)}
.pt-res label.ro{cursor:default}
.pt-acoes{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-top:22px;padding-top:16px;border-top:1px solid var(--line-soft)}
.pt-acoes .dir{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.pt-hist{font-size:12.5px;color:var(--mut);padding:8px 0;border-top:1px solid var(--line-soft)}
@media(max-width:720px){.pt-resumo{grid-template-columns:1fr 1fr}.pt-det{padding:16px}.pt-forn{padding:14px}.pt-acoes .btn{flex:1}.pt-acoes .dir{width:100%}}
</style>"""

JS = r"""<script>
/* IAG-307 v2 parecer tecnico do requisitante */
var PT={lista:[],det:null,alvo:'',voltar:false,ocupado:false,envio:0};
var PT_EXT=['pdf','png','jpg','jpeg','doc','docx','xls','xlsx','txt','csv'];
(function(){var v=String(window.NX_VIEW||'');if(v.indexOf('parecer:')===0)PT.alvo=v.slice(8)})();
function ptA(s){return esc(s).replace(/"/g,'&quot;')}
function ptUrl(u){u=String(u||'');return /^https:\/\//i.test(u)?u:'#'}
function ptIco(n,s){var P={clip:'<path d="M21.4 11.1l-9.2 9.2a6 6 0 0 1-8.5-8.5l9.2-9.2a4 4 0 0 1 5.7 5.7l-9.2 9.2a2 2 0 0 1-2.8-2.8l8.5-8.5"/>',up:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M17 8l-5-5-5 5"/><path d="M12 3v12"/>',file:'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>',img:'<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/>',x:'<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/>'};return '<svg viewBox="0 0 24 24" width="'+(s||16)+'" height="'+(s||16)+'" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(P[n]||'')+'</svg>'}
function ptRes(r){return r==='aprovado'?'Aprovado':(r==='aprovado_ressalvas'?'Aprovado com ressalvas':(r==='reprovado'?'Reprovado':''))}
function ptTom(r){return r==='aprovado'?'ok':(r==='reprovado'?'err':'warn')}
function ptChip(st,r){if(st==='pendente')return '<span class="pt-chip pend">Aguardando seu parecer</span>';return '<span class="pt-chip '+ptTom(r)+'">'+esc(ptRes(r)||'Devolvido')+'</span>'}
function ptMoeda(v,m){var n=Number(String(v==null?'':v).replace(',','.'));if(isNaN(n))return esc(v);try{return n.toLocaleString('pt-BR',{style:'currency',currency:m||'BRL'})}catch(e){return 'R$ '+n.toFixed(2)}}
function ptData(s){var m=String(s||'').match(/(\d{4})-(\d{2})-(\d{2})[ T]?(\d{2}:\d{2})?/);return m?(m[3]+'/'+m[2]+'/'+m[1]+(m[4]?' '+m[4]:'')):esc(s||'')}
async function ptListar(){var r=await api({acao:'ParecerTecnico',op:'listar'});if(r.ok!=='S')return {erro:r.erro||'N\u00e3o foi poss\u00edvel carregar.'};var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}return d}
async function ptResumoMinhas(){var box=el('mq_parecer');if(!box)return;var d=await ptListar();var p=(d.pareceres||[]).filter(function(x){return x.status==='pendente'});
if(!p.length){box.innerHTML='';return}
box.innerHTML='<div class="pt-aviso"><b>'+(p.length===1?'1 parecer t\u00e9cnico aguardando voc\u00ea':p.length+' pareceres t\u00e9cnicos aguardando voc\u00ea')+'</b><div class="mq-sub" style="margin-bottom:4px">Compras pediu a sua avalia\u00e7\u00e3o t\u00e9cnica das propostas.</div>'+p.map(function(x){return '<div class="pt-linha"><span><b>'+esc(x.rfq)+'</b> \u00b7 '+esc(x.item||'')+' \u00b7 pedido por '+esc(x.solicitado_por||'Compras')+' em '+ptData(x.solicitado_em)+'</span><button class="btn mini" type="button" data-pt-ir="'+ptA(x.rfq)+'">Responder</button></div>'}).join('')+'</div>'}
function ptIr(rfq){PT.alvo=rfq||'';PT.voltar=(String(window.NX_VIEW||'')==='minhas');tab('parecer');var tb=document.querySelector('.topbar b');if(tb)tb.textContent='Parecer t\u00e9cnico';var b=el('pt_voltar');if(b)b.style.display=PT.voltar?'':'none'}
function ptVoltar(){PT.alvo='';tab('minhas');var tb=document.querySelector('.topbar b');if(tb)tb.textContent='Minhas requisi\u00e7\u00f5es'}
function ptRenderLista(){var box=el('pt_lista');
box.innerHTML='<div class="pt-lista">'+PT.lista.map(function(x){return '<div class="mq-card'+(x.rfq===PT.alvo?' sel':'')+'" data-pt-abrir="'+ptA(x.rfq)+'" role="button" tabindex="0"><div class="mq-top"><div><h3>'+esc(x.rfq)+'</h3><div class="mq-sub">'+esc(x.item||'')+' \u00b7 pedido por '+esc(x.solicitado_por||'Compras')+' em '+ptData(x.solicitado_em)+(x.devolvido_em?' \u00b7 devolvido em '+ptData(x.devolvido_em):'')+'</div></div>'+ptChip(x.status,x.resultado)+'</div></div>'}).join('')+'</div>'}
async function ptCarregar(){var box=el('pt_lista');box.innerHTML='<div class="spin">Carregando\u2026</div>';var d=await ptListar();
if(d.erro){box.innerHTML='<div class="empty">'+esc(d.erro)+'</div>';el('pt_det').innerHTML='';return}
PT.lista=d.pareceres||[];
if(!PT.lista.length){box.innerHTML='<div class="empty">Nenhum parecer t\u00e9cnico pedido para voc\u00ea. Quando Compras pedir, ele aparece aqui e em Minhas requisi\u00e7\u00f5es.</div>';el('pt_det').innerHTML='';return}
var alvo=PT.alvo||((PT.lista.filter(function(x){return x.status==='pendente'})[0]||PT.lista[0]||{}).rfq)||'';PT.alvo=alvo;ptRenderLista();if(alvo)ptAbrir(alvo);else el('pt_det').innerHTML=''}
async function ptAbrir(rfq){var box=el('pt_det');PT.alvo=rfq;if(PT.lista.length)ptRenderLista();box.innerHTML='<div class="pt-det"><div class="spin">Abrindo o parecer\u2026</div></div>';var r=await api({acao:'ParecerTecnico',op:'abrir',chaveRFQ:rfq});
if(r.ok!=='S'){box.innerHTML='<div class="empty">'+esc(r.erro||'N\u00e3o foi poss\u00edvel abrir.')+'</div>';return}
try{PT.det=JSON.parse(r.dados_json||'{}')}catch(e){PT.det=null}if(!PT.det){box.innerHTML='<div class="empty">Resposta inv\u00e1lida.</div>';return}ptRender()}
function ptRo(){return !PT.det||!PT.det.parecer||PT.det.parecer.status!=='pendente'}
function ptExt(n){return (String(n||'').split('.').pop()||'').toLowerCase()}
function ptArqs(alvo){var ro=ptRo();var L=(PT.det.anexos||[]).filter(function(a){return a.alvo===alvo});
if(!L.length)return ro?'<span class="pt-none">Sem anexos.</span>':'';
return '<div class="pt-files">'+L.map(function(a){var im=['png','jpg','jpeg'].indexOf(ptExt(a.nome))>-1;return '<div class="pt-fc"><span class="ic">'+ptIco(im?'img':'file',16)+'</span><a href="'+ptA(ptUrl(a.url))+'" target="_blank" rel="noopener" title="Abrir '+ptA(a.nome)+'">'+esc(a.nome)+'</a><span class="ext">'+esc(ptExt(a.nome))+'</span>'+(ro?'':'<button type="button" class="pt-rm" data-pt-rm="'+ptA(a.id)+'" title="Remover anexo" aria-label="Remover '+ptA(a.nome)+'">'+ptIco('x',16)+'</button>')+'</div>'}).join('')+'</div>'}
function ptDrop(alvo,rot){if(ptRo())return '';return '<label class="pt-drop" data-pt-drop="'+alvo+'"><input type="file" multiple data-pt-file="'+alvo+'" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.xls,.xlsx,.txt,.csv"><span class="ic">'+ptIco('up',18)+'</span><span class="tx"><span><b>'+rot+'</b> ou arraste o arquivo aqui</span><small>PDF, imagem, Word, Excel, TXT ou CSV \u00b7 at\u00e9 3 MB cada</small></span></label>'}
function ptBox(alvo,rot){return ptArqs(alvo)+ptDrop(alvo,rot)}
function ptAtualizaBoxes(){(PT.det.propostas||[]).map(function(x){return x.chave}).concat(['GERAL']).forEach(function(k){var bx=el('pt_a_'+k);if(bx)bx.innerHTML=ptBox(k,k==='GERAL'?'Escolher especifica\u00e7\u00e3o':'Escolher laudo')})}
function ptRender(){var d=PT.det,q=d.rfq||{},p=d.parecer||{},ro=ptRo(),box=el('pt_det');var forn=p.forn||{};
var h='<div class="pt-det"><div class="pt-head"><div><h3>'+esc(q.item||q.rfq)+'</h3><div class="mq-sub">'+esc(q.rfq)+' \u00b7 RC '+esc(q.rc||'')+'</div></div>'+ptChip(p.status,p.resultado)+'</div>';
h+='<div class="pt-resumo"><div class="pt-ri"><span>Quantidade</span><b>'+esc((q.qtd||'\u2014')+' '+(q.unidade||''))+'</b></div><div class="pt-ri"><span>Categoria</span><b title="'+ptA(q.categoria||'')+'">'+esc(q.categoria||'\u2014')+'</b></div><div class="pt-ri"><span>Pedido por</span><b title="'+ptA(p.solicitado_por||'')+'">'+esc(p.solicitado_por||'Compras')+'</b></div><div class="pt-ri"><span>Pedido em</span><b>'+ptData(p.solicitado_em)+'</b></div></div>';
if(p.mensagem)h+='<div class="pt-info"><b>Mensagem de Compras:</b> '+esc(p.mensagem)+'</div>';
if(ro)h+='<div class="pt-info '+ptTom(p.resultado)+'">Parecer <b>'+esc(ptRes(p.resultado))+'</b> devolvido para Compras em '+ptData(p.devolvido_em)+'. Somente leitura.</div>';
var props=d.propostas||[];
h+='<div class="pt-sec"><div class="pt-sec-t">Propostas <span class="n">'+props.length+'</span></div>';
if(!props.length)h+='<div class="empty">Nenhuma proposta nesta cota\u00e7\u00e3o.</div>';
props.forEach(function(x){var c=(forn[x.chave]||{}).comentario||'';
h+='<div class="pt-forn"><div class="pt-forn-h"><div class="pt-forn-n">'+esc(x.fornecedor||'Fornecedor')+'</div>'+(x.status?'<span class="pt-chip neu">'+esc(x.status)+'</span>':'')+'</div>'+
'<div class="pt-resumo" style="margin-top:10px"><div class="pt-ri"><span>Pre\u00e7o</span><b>'+ptMoeda(x.preco,x.moeda)+'</b></div><div class="pt-ri"><span>Prazo de entrega</span><b>'+esc(x.prazo?x.prazo+(/^\d+$/.test(String(x.prazo))?' dias':''):'\u2014')+'</b></div><div class="pt-ri"><span>Pagamento</span><b title="'+ptA(x.condicao||'')+'">'+esc(x.condicao||'\u2014')+'</b></div></div>'+
(x.obs?'<div class="pt-obs">'+esc(x.obs)+'</div>':'')+
((x.anexos||[]).length?'<div class="pt-pa">'+x.anexos.map(function(a){return '<a href="'+ptA(ptUrl(a.url))+'" target="_blank" rel="noopener">'+ptIco('clip',13)+' '+esc(a.nome)+'</a>'}).join('')+'</div>':'')+
'<label for="pt_c_'+x.chave+'">Seu coment\u00e1rio sobre este fornecedor</label><textarea id="pt_c_'+x.chave+'" maxlength="2000" rows="3"'+(ro?' readonly':'')+' data-pt-cnt="2000" placeholder="Atende \u00e0 especifica\u00e7\u00e3o? H\u00e1 algum risco t\u00e9cnico?">'+esc(c)+'</textarea>'+
'<div class="pt-sub-t">Laudos deste fornecedor</div><div id="pt_a_'+x.chave+'"></div></div>'});
h+='</div><div class="pt-sec"><div class="pt-sec-t">Coment\u00e1rio geral</div><textarea id="pt_geral" maxlength="4000" rows="4"'+(ro?' readonly':'')+' data-pt-cnt="4000" placeholder="Resumo da sua avalia\u00e7\u00e3o. Obrigat\u00f3rio para Aprovado com ressalvas e Reprovado.">'+esc(p.geral||'')+'</textarea>'+
'<div class="pt-sub-t">Especifica\u00e7\u00f5es e documentos gerais</div><div id="pt_a_GERAL"></div></div>';
var OPS=[['aprovado','Aprovado','Atende ao que foi pedido.'],['aprovado_ressalvas','Aprovado com ressalvas','Atende, com pontos de aten\u00e7\u00e3o.'],['reprovado','Reprovado','N\u00e3o atende ao que foi pedido.']];
h+='<div class="pt-sec"><div class="pt-sec-t">Seu parecer</div><div class="pt-res" role="radiogroup" aria-label="Seu parecer">'+OPS.map(function(o){var on=p.resultado===o[0];return '<label class="'+ptTom(o[0])+(on?' on':'')+(ro?' ro':'')+'"><input type="radio" name="pt_res" value="'+o[0]+'"'+(on?' checked':'')+(ro?' disabled':'')+'><span>'+o[1]+'<small>'+o[2]+'</small></span></label>'}).join('')+'</div></div>';
if(!ro)h+='<div class="pt-acoes"><span class="mq-sub" id="pt_salvo">O rascunho fica guardado at\u00e9 voc\u00ea devolver.</span><div class="dir"><button class="btn ghost" type="button" id="pt_salvar" onclick="ptSalvar()">Salvar rascunho</button><button class="btn" type="button" id="pt_devolver" onclick="ptDevolver()">Devolver para Compras</button></div></div>';
if((d.historico||[]).length)h+='<div class="pt-sec"><div class="pt-sec-t">Pareceres anteriores</div>'+d.historico.map(function(x){return '<div class="pt-hist"><span class="pt-chip '+ptTom(x.resultado)+'">'+esc(x.resultado_txt||'')+'</span> Pedido '+esc(x.ciclo)+', devolvido em '+ptData(x.devolvido_em)+(x.geral?' \u00b7 '+esc(x.geral):'')+'</div>'}).join('')+'</div>';
h+='</div>';box.innerHTML=h;ptAtualizaBoxes();
if(ro)Array.prototype.forEach.call(box.querySelectorAll('textarea'),function(t){t.placeholder='Sem coment\u00e1rio.'});else Array.prototype.forEach.call(box.querySelectorAll('textarea[data-pt-cnt]'),ptConta)}
function ptConta(t){var m=Number(t.getAttribute('data-pt-cnt'));var s=t.nextElementSibling;if(!s||!s.classList.contains('pt-cnt')){s=document.createElement('small');s.className='pt-cnt';t.parentNode.insertBefore(s,t.nextSibling)}s.textContent=(t.value||'').length+' / '+m}
function ptColetar(){var f={};(PT.det.propostas||[]).forEach(function(x){var t=el('pt_c_'+x.chave);var v=t?(t.value||'').trim():'';if(v)f[x.chave]={comentario:v}});var rs=document.querySelector('input[name="pt_res"]:checked');return {geral:((el('pt_geral')||{}).value||'').trim(),forn:f,resultado:rs?rs.value:''}}
async function ptSalvar(){if(PT.ocupado)return;var c=ptColetar();PT.ocupado=true;var b=el('pt_salvar');if(b){b.disabled=true;b.textContent='Salvando\u2026'}var r=await api({acao:'ParecerTecnico',op:'salvar',chaveRFQ:PT.alvo,geral:c.geral,forn:c.forn});PT.ocupado=false;if(b){b.disabled=false;b.textContent='Salvar rascunho'}
if(r.ok==='S'){var s=el('pt_salvo');if(s)s.textContent='Rascunho salvo \u00e0s '+new Date().toLocaleTimeString('pt-BR');toast('Rascunho salvo.')}else{toast(r.erro||'Falha ao salvar.',true)}}
async function ptDevolver(){if(PT.ocupado)return;if(PT.envio){toast('Aguarde o envio dos anexos terminar.',true);return}var c=ptColetar();if(!c.resultado){toast('Escolha o parecer: Aprovado, Aprovado com ressalvas ou Reprovado.',true);return}
if(c.resultado!=='aprovado'&&!c.geral){toast('Explique no coment\u00e1rio geral o motivo das ressalvas ou da reprova\u00e7\u00e3o.',true);var g=el('pt_geral');if(g)g.focus();return}
if(!confirm('Devolver para Compras com o parecer "'+ptRes(c.resultado)+'"? Depois de devolvido, o parecer n\u00e3o pode mais ser alterado.'))return;
PT.ocupado=true;var b=el('pt_devolver');if(b){b.disabled=true;b.textContent='Enviando\u2026'}
var r=await api({acao:'ParecerTecnico',op:'devolver',chaveRFQ:PT.alvo,geral:c.geral,forn:c.forn,resultado:c.resultado});PT.ocupado=false;
if(r.ok==='S'){var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}toast('Parecer devolvido para Compras.'+(d.notificacao==='email'?' Compras foi avisada por e-mail.':''));ptCarregar();ptResumoMinhas()}
else{if(b){b.disabled=false;b.textContent='Devolver para Compras'}toast(r.erro||'Falha ao devolver.',true)}}
function ptLer(f){return new Promise(function(ok,ko){var rd=new FileReader();rd.onload=function(){ok(String(rd.result||''))};rd.onerror=function(){ko(rd.error)};rd.readAsDataURL(f)})}
async function ptEnviar(alvo,files){if(ptRo())return;var L=Array.prototype.slice.call(files||[]);if(!L.length)return;
var zona=document.querySelector('[data-pt-drop="'+alvo+'"]');var ok=0;PT.envio++;
for(var i=0;i<L.length;i++){var f=L[i];
if(PT_EXT.indexOf(ptExt(f.name))<0){toast('"'+f.name+'": tipo de arquivo n\u00e3o aceito.',true);continue}
if(f.size>3*1024*1024){toast('"'+f.name+'" passa de 3 MB.',true);continue}
if(zona){zona.classList.add('busy');var tx=zona.querySelector('.tx');if(tx)tx.innerHTML='<span><b>Enviando '+esc(f.name)+'\u2026</b></span><small>'+(i+1)+' de '+L.length+'</small>'}
try{var b64=await ptLer(f);var r=await api({acao:'ParecerTecnico',op:'anexar',chaveRFQ:PT.alvo,alvo:alvo,nome:f.name,tipo:f.type||'',base64:b64});
if(r.ok==='S'){var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}if(d.anexos)PT.det.anexos=d.anexos;ok++}else{toast((r.erro||'Falha ao anexar')+' ('+f.name+')',true)}}catch(e){toast('N\u00e3o foi poss\u00edvel ler "'+f.name+'".',true)}}
PT.envio--;ptAtualizaBoxes();if(ok)toast(ok===1?'Anexo enviado.':ok+' anexos enviados.')}
async function ptRemover(id,bt){var a=(PT.det.anexos||[]).filter(function(x){return x.id===id})[0];if(!a)return;
if(!confirm('Remover o anexo "'+a.nome+'" deste parecer?'))return;if(bt)bt.disabled=true;
var r=await api({acao:'ParecerTecnico',op:'remover_anexo',chaveRFQ:PT.alvo,id:id});
if(r.ok==='S'){var d={};try{d=JSON.parse(r.dados_json||'{}')}catch(e){}PT.det.anexos=d.anexos||(PT.det.anexos||[]).filter(function(x){return x.id!==id});ptAtualizaBoxes();toast('Anexo removido.')}
else{if(bt)bt.disabled=false;toast(r.erro||'Falha ao remover.',true)}}
document.addEventListener('click',function(e){var t=e.target&&e.target.closest?e.target.closest('[data-pt-ir],[data-pt-abrir],[data-pt-rm]'):null;if(!t)return;
if(t.hasAttribute('data-pt-ir'))ptIr(t.getAttribute('data-pt-ir'));else if(t.hasAttribute('data-pt-rm')){e.preventDefault();ptRemover(t.getAttribute('data-pt-rm'),t)}else ptAbrir(t.getAttribute('data-pt-abrir'))});
document.addEventListener('keydown',function(e){var t=e.target;if((e.key==='Enter'||e.key===' ')&&t&&t.hasAttribute&&t.hasAttribute('data-pt-abrir')){e.preventDefault();ptAbrir(t.getAttribute('data-pt-abrir'))}});
document.addEventListener('change',function(e){var t=e.target;if(!t||!t.getAttribute)return;
if(t.hasAttribute('data-pt-file')){var fs=t.files;ptEnviar(t.getAttribute('data-pt-file'),fs).then(function(){try{t.value=''}catch(x){}})}
else if(t.name==='pt_res'){Array.prototype.forEach.call(document.querySelectorAll('.pt-res label'),function(l){var i=l.querySelector('input');l.classList.toggle('on',!!(i&&i.checked))})}});
document.addEventListener('input',function(e){var t=e.target;if(t&&t.hasAttribute&&t.hasAttribute('data-pt-cnt'))ptConta(t)});
['dragenter','dragover'].forEach(function(ev){document.addEventListener(ev,function(e){var z=e.target&&e.target.closest?e.target.closest('[data-pt-drop]'):null;if(!z)return;e.preventDefault();z.classList.add('over')})});
if(String(window.NX_VIEW||'').indexOf('parecer')===0){ptCarregar()}
['dragleave','drop'].forEach(function(ev){document.addEventListener(ev,function(e){var z=e.target&&e.target.closest?e.target.closest('[data-pt-drop]'):null;if(!z)return;e.preventDefault();if(ev==='dragleave'&&e.relatedTarget&&z.contains(e.relatedTarget))return;z.classList.remove('over');if(ev==='drop'&&e.dataTransfer)ptEnviar(z.getAttribute('data-pt-drop'),e.dataTransfer.files)})});
</script>"""


def patch(h):
    """Instalacao nova (ambiente sem o IAG-307)."""
    assert MARCA not in h, "IAG-307 ja aplicado neste HTML (use upgrade)"
    h = V1.patch(h)
    return upgrade(h)


def upgrade(h):
    """Troca HTML/CSS/JS da v1 pela v2 (o resto do patch da v1 continua igual)."""
    assert MARCA in h, "IAG-307 v1 nao encontrado"
    assert MARCA2 not in h, "IAG-307 v2 ja aplicado"
    h = _rep(h, V1.TB_HTML, TB_HTML)
    h = _rep(h, V1.CSS, CSS)
    h = _rep(h, V1.JS, JS)
    # bug da v1: a visao "parecer" chamava ptCarregar antes do script do parecer existir (tela presa em "Carregando")
    h = _rep(h, "if(t==='parecer')ptCarregar();}", "if(t==='parecer'&&typeof ptCarregar==='function')ptCarregar();}")
    return h
