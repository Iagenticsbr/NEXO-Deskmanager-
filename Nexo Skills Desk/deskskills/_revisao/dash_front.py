# -*- coding: utf-8 -*-
"""HTML da Sala de Comando (PARSE_Page_Html do 8704). Mantem shim de localStorage, URL_T e .nxlogo.
Abas acessiveis, graficos SVG/CSS puro, seletor de periodo, estados honestos, responsivo 390-1366."""

# shim de localStorage (identico ao atual) - mantido intacto
SHIM = r"""(function(){try{window.localStorage.getItem('__ls_probe__');}catch(e){var _m={};Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:function(k){return Object.prototype.hasOwnProperty.call(_m,k)?_m[k]:null;},setItem:function(k,v){_m[k]=String(v);},removeItem:function(k){delete _m[k];},clear:function(){_m={};},key:function(i){return Object.keys(_m)[i]||null;},get length(){return Object.keys(_m).length;}}});}try{window.sessionStorage.getItem('__ss_probe__');}catch(e2){var _s={};Object.defineProperty(window,'sessionStorage',{configurable:true,value:{getItem:function(k){return Object.prototype.hasOwnProperty.call(_s,k)?_s[k]:null;},setItem:function(k,v){_s[k]=String(v);},removeItem:function(k){delete _s[k];},clear:function(){_s={};}}});}})();"""

LOGO = r"""<span class="nxlogo" style="display:inline-flex;align-items:center;gap:8px;vertical-align:middle"><svg viewBox="0 0 330 243" width="28" height="20" role="img" aria-label="Nexo"><defs><linearGradient id="nxg70" gradientUnits="userSpaceOnUse" x1="14" y1="0" x2="316" y2="0"><stop offset="0" stop-color="#6B9EF8"/><stop offset=".38" stop-color="#6C66F3"/><stop offset=".72" stop-color="#7607E8"/><stop offset="1" stop-color="#3B1478"/></linearGradient></defs><g fill="none" stroke="url(#nxg70)" stroke-width="14"><circle cx="45" cy="121" r="24"/><circle cx="45" cy="201" r="24"/><circle cx="125" cy="41" r="24"/><circle cx="125" cy="121" r="24"/><circle cx="125" cy="201" r="24"/><circle cx="205" cy="121" r="24"/><circle cx="285" cy="201" r="24"/><path d="M45 145v32M125 65v32M142 184l46-46M222 138l46 46"/></g></svg><span style="font-weight:800;letter-spacing:-.02em;font-size:15px;color:#131723;font-family:inherit">Nexo</span></span>"""

URL_T = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8704.KYorlNXSRz9PTKmj2ZcdiL4veOXCJcIys3xWJZYVh966nCFTsGnUdpWENUMlASVQ"

CSS = r"""
:root{--escuro:#060E28;--vibrante:#0237FF;--claro:#A9DBFF;--cinza:#EEF2FB;--mut:#4A5565;--faint:#8B96A8;--line:rgba(6,14,40,.10);--ok:#009B3A;--warn:#B9770E;--err:#D92D20;--font:'Hanken Grotesk',system-ui,sans-serif}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:var(--font);background:var(--cinza);color:var(--escuro);font-size:14px;line-height:1.5}
.top{background:#fff;border-bottom:1px solid var(--line);padding:12px 20px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;position:sticky;top:0;z-index:5}
.top b{font-size:15.5px;font-weight:700}
.top .sp{margin-left:auto}
.top small{color:var(--faint);font-size:11.5px}
.seg{display:inline-flex;background:var(--cinza);border:1px solid var(--line);border-radius:10px;padding:2px;gap:2px}
.seg button{background:transparent;border:0;border-radius:8px;padding:5px 10px;font:inherit;font-size:12px;font-weight:600;color:var(--mut);cursor:pointer}
.seg button[aria-pressed=true]{background:#fff;color:var(--vibrante);box-shadow:0 1px 2px rgba(6,14,40,.08)}
.btn{background:#fff;color:var(--vibrante);border:1px solid var(--claro);border-radius:10px;padding:7px 14px;font-size:12.5px;font-weight:600;cursor:pointer;font-family:inherit}
.btn:focus-visible,.seg button:focus-visible,[role=tab]:focus-visible{outline:3px solid var(--vibrante);outline-offset:2px}
.tabs{background:#fff;border-bottom:1px solid var(--line);padding:0 20px;display:flex;gap:4px;overflow-x:auto;position:sticky;top:49px;z-index:4}
[role=tab]{background:transparent;border:0;border-bottom:2px solid transparent;padding:11px 12px;font:inherit;font-size:13px;font-weight:600;color:var(--mut);cursor:pointer;white-space:nowrap}
[role=tab][aria-selected=true]{color:var(--vibrante);border-bottom-color:var(--vibrante)}
.wrap{max-width:1200px;margin:20px auto;padding:0 20px}
[role=tabpanel]:focus{outline:none}
.kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px;margin-bottom:18px}
.k{background:#fff;border:1px solid var(--line);border-radius:16px;padding:15px 17px}
.k span{display:block;font-size:11.5px;color:var(--mut);font-weight:600}
.k b{display:block;font-size:27px;font-weight:800;letter-spacing:-.02em;margin-top:2px;overflow-wrap:anywhere}
.k.alerta b{color:var(--err)}
.k.good b{color:var(--ok)}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-bottom:18px}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 20px}
.card.full{grid-column:1/-1}
h2{font-size:14.5px;font-weight:700;margin-bottom:4px}
.sub{color:var(--faint);font-size:12px;margin-bottom:12px}
.row{display:flex;align-items:center;gap:10px;margin:9px 0;font-size:13px}
.row .n{flex:0 0 150px;color:var(--mut);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.row .bar{flex:1;height:9px;background:var(--cinza);border-radius:99px;overflow:hidden}
.row .bar i{display:block;height:100%;background:var(--vibrante);border-radius:99px}
.row .v{flex:0 0 94px;text-align:right;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.empty{color:var(--faint);font-size:13px;padding:20px;text-align:center;background:var(--cinza);border-radius:12px}
.note{color:var(--warn);font-size:12px;background:#FEF6E7;border:1px solid #F6E2B8;border-radius:10px;padding:10px 12px;margin-top:10px}
.tw{overflow-x:auto}
table{width:100%;border-collapse:collapse;min-width:560px}
th,td{padding:9px 11px;text-align:left;border-bottom:1px solid rgba(6,14,40,.06);font-size:12.5px;vertical-align:top}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
th{font-size:10.5px;text-transform:uppercase;letter-spacing:.06em;color:var(--faint);background:var(--cinza);position:sticky;top:0}
.tag{display:inline-block;padding:2px 9px;border-radius:99px;font-size:11px;font-weight:600;background:var(--cinza);color:var(--mut)}
.tag.err{background:#FDEBEC;color:var(--err)}
.tag.ok{background:#E6F6EC;color:var(--ok)}
.funil{display:flex;flex-direction:column;gap:7px}
.fstep{display:flex;align-items:center;gap:10px}
.fstep .fn{flex:0 0 150px;font-size:12.5px;color:var(--mut)}
.fbarw{flex:1;background:var(--cinza);border-radius:8px;overflow:hidden}
.fbar{background:linear-gradient(90deg,var(--vibrante),#4169ff);color:#fff;font-size:12px;font-weight:700;padding:7px 10px;border-radius:8px;white-space:nowrap;min-width:40px}
.fstep .fc{flex:0 0 54px;text-align:right;font-size:11.5px;color:var(--faint);font-weight:600}
.donutwrap{display:flex;align-items:center;gap:18px;flex-wrap:wrap}
.leg{list-style:none;font-size:12.5px;display:flex;flex-direction:column;gap:6px}
.leg li{display:flex;align-items:center;gap:7px}
.leg .sw{width:11px;height:11px;border-radius:3px;flex:none}
.ins{list-style:none;display:flex;flex-direction:column;gap:9px}
.ins li{background:var(--cinza);border-radius:10px;padding:11px 13px;font-size:13px;display:flex;gap:9px;align-items:flex-start}
.ins li::before{content:"";flex:none;width:8px;height:8px;border-radius:50%;background:var(--vibrante);margin-top:6px}
.loading{color:var(--faint);text-align:center;padding:40px;grid-column:1/-1}
.errbox{color:var(--err);background:#FDEBEC;border:1px solid #F3C6C9;border-radius:12px;padding:16px;grid-column:1/-1}
.sronly{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
@media(max-width:720px){.top{padding:10px 14px}.tabs{top:45px;padding:0 10px}.wrap{padding:0 12px;margin:14px auto}.row .n,.fstep .fn{flex-basis:98px}.k b{font-size:23px}}
"""

JS = r"""
var URL_T="__URL_T__";
var PERIODO=90, DADOS=null;
function esc(s){var d=document.createElement('div');d.textContent=(s==null?'':s);return d.innerHTML}
function moeda(n){try{return 'R$ '+Number(n||0).toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});}catch(e){return 'R$ '+(n||0)}}
function num(n){try{return Number(n||0).toLocaleString('pt-BR');}catch(e){return ''+(n||0)}}
function ctx(){return (window.NX_CTX&&window.NX_CTX.ctx)||'';}
function el(id){return document.getElementById(id);}

function setPeriodo(d,btn){PERIODO=d;var bs=document.querySelectorAll('#seg button');for(var i=0;i<bs.length;i++)bs[i].setAttribute('aria-pressed', bs[i]===btn?'true':'false');carregar();}
function selTab(name){
 var ts=document.querySelectorAll('[role=tab]');for(var i=0;i<ts.length;i++){var on=ts[i].dataset.tab===name;ts[i].setAttribute('aria-selected',on?'true':'false');ts[i].tabIndex=on?0:-1;}
 var ps=document.querySelectorAll('[role=tabpanel]');for(var j=0;j<ps.length;j++){ps[j].hidden=ps[j].dataset.tab!==name;}
}
function tabKey(e){
 var ts=Array.prototype.slice.call(document.querySelectorAll('[role=tab]'));
 var i=ts.indexOf(e.target),n=i;
 if(e.key==='ArrowRight')n=(i+1)%ts.length;else if(e.key==='ArrowLeft')n=(i-1+ts.length)%ts.length;else if(e.key==='Home')n=0;else if(e.key==='End')n=ts.length-1;else return;
 e.preventDefault();ts[n].focus();selTab(ts[n].dataset.tab);
}

function barras(arr,campoNome,campoVal,fmt){
 if(!arr||!arr.length)return '<div class="empty">Sem dados no periodo.</div>';
 var mx=1;arr.forEach(function(x){mx=Math.max(mx,Number(x[campoVal])||0)});
 return arr.map(function(x){var v=Number(x[campoVal])||0;var w=Math.round(v/mx*100);
  return '<div class="row"><span class="n" title="'+esc(x[campoNome])+'">'+esc(x[campoNome])+'</span><span class="bar"><i style="width:'+w+'%"></i></span><span class="v">'+(fmt?fmt(v):num(v))+'</span></div>';}).join('');
}

function donut(items){
 // items: [{label,valor,cor}]
 var tot=items.reduce(function(a,b){return a+(Number(b.valor)||0)},0);
 if(tot<=0)return '<div class="empty">Sem gasto registrado no periodo.</div>';
 var r=52,c=2*Math.PI*r,off=0,segs='';
 items.forEach(function(it){var frac=(Number(it.valor)||0)/tot;var len=frac*c;
  segs+='<circle cx="70" cy="70" r="'+r+'" fill="none" stroke="'+it.cor+'" stroke-width="20" stroke-dasharray="'+len+' '+(c-len)+'" stroke-dashoffset="'+(-off)+'" transform="rotate(-90 70 70)"><title>'+esc(it.label)+': '+moeda(it.valor)+'</title></circle>';off+=len;});
 var leg=items.map(function(it){return '<li><span class="sw" style="background:'+it.cor+'"></span>'+esc(it.label)+' · '+moeda(it.valor)+'</li>';}).join('');
 return '<div class="donutwrap"><svg viewBox="0 0 140 140" width="140" height="140" role="img" aria-label="Spend por categoria"><circle cx="70" cy="70" r="'+r+'" fill="none" stroke="var(--cinza)" stroke-width="20"/>'+segs+'</svg><ul class="leg">'+leg+'</ul></div>';
}
var CORES=['#0237FF','#6C66F3','#009B3A','#B9770E','#7607E8','#4169ff','#8B96A8','#A9DBFF'];

function funil(arr){
 if(!arr||!arr.length)return '<div class="empty">Sem dados.</div>';
 var mx=Math.max.apply(null,arr.map(function(x){return x.qtd||0}).concat([1]));
 return '<div class="funil">'+arr.map(function(x,i){var w=Math.max(8,Math.round((x.qtd||0)/mx*100));
  return '<div class="fstep"><span class="fn">'+esc(x.etapa)+'</span><span class="fbarw"><span class="fbar" style="width:'+w+'%">'+num(x.qtd)+'</span></span><span class="fc">'+(i>0?x.conv_pct+'%':'')+'</span></div>';}).join('')+'</div>';
}

function render(){
 var d=DADOS;if(!d)return;
 var k=d.kpis||{};
 // ---- Visao geral ----
 el('kp').innerHTML=[
  ['RCs',num(k.rcs_total),''],
  ['Aguardando aprovacao',num(k.rcs_aguardando_aprovacao),(k.rcs_aguardando_aprovacao>0?'alerta':'')],
  ['Cotacoes em andamento',num(k.cotacoes_em_andamento),''],
  ['Cotacoes finalizadas',num(k.cotacoes_finalizadas),''],
  ['Ordens de compra',num(k.ocs_total),''],
  ['Valor em OC',moeda(k.valor_total_oc),''],
  ['Saving total',moeda(k.saving_total)+' ('+(k.saving_pct||0)+'%)',(k.saving_total>0?'good':'')],
  ['Fora do SLA',num(k.cotacoes_fora_do_sla),(k.cotacoes_fora_do_sla>0?'alerta':'')]
 ].map(function(x){return '<div class="k '+x[2]+'"><span>'+x[0]+'</span><b>'+x[1]+'</b></div>';}).join('');
 var est=d.estrategico||{};
 el('funilvg').innerHTML=funil(est.funil);
 el('ins').innerHTML=(est.insights&&est.insights.length)?est.insights.map(function(t){return '<li>'+esc(t)+'</li>';}).join(''):'<div class="empty">Sem insights no periodo.</div>';
 // casos criticos via Resumo (preenchido por carregarResumo)

 // ---- Uso ----
 var u=d.uso_por_area||{};
 el('uso_cc').innerHTML=barras(u.centro_custo,'nome','valor',moeda);
 el('uso_cat').innerHTML=barras(u.categoria,'nome','valor',moeda);
 var uu=d.uso_por_usuario||[];
 el('uso_user').innerHTML=uu.length?uu.map(function(x){return '<tr><td>'+esc(x.nome)+'</td><td class="num">'+num(x.rcs)+'</td><td class="num">'+moeda(x.valor)+'</td><td>'+esc(x.ultima_atividade||'-')+'</td></tr>';}).join(''):'<tr><td colspan="4"><div class="empty">Sem solicitantes no periodo.</div></td></tr>';

 // ---- Saving ----
 var s=d.saving||{};
 var sc=s.por_cotacao||[];
 el('sav_cot').innerHTML=sc.length?sc.map(function(x){return '<tr><td>'+esc(x.rfq)+'</td><td>'+esc(x.item)+'</td><td class="num">'+moeda(x.estimado)+'</td><td class="num">'+moeda(x.fechado)+'</td><td class="num">'+moeda(x.saving)+'</td><td class="num">'+x.saving_pct+'%</td></tr>';}).join(''):'<tr><td colspan="6"><div class="empty">Sem cotacoes fechadas no periodo.</div></td></tr>';
 el('sav_nota').innerHTML=s.nota?'<div class="note">'+esc(s.nota)+'</div>':'';
 el('sav_cat').innerHTML=barras(s.por_categoria,'categoria','saving',moeda);

 // ---- Negociacoes ----
 var ng=d.negociacoes||{};
 function linhasNeg(arr){return (arr&&arr.length)?arr.map(function(x){return '<tr><td>'+esc(x.rfq)+'</td><td>'+esc(x.item)+'</td><td>'+esc(x.categoria)+'</td><td class="num">'+x.respondidos+'/'+x.convidados+'</td><td class="num">'+x.dias_em_aberto+'</td><td><span class="tag '+(x.sla_estourou==='S'?'err':'ok')+'">'+(x.sla_estourou==='S'?'estourou':'ok')+'</span></td><td>'+esc(x.oc||'-')+'</td></tr>';}).join(''):'<tr><td colspan="7"><div class="empty">Nenhuma.</div></td></tr>';}
 el('neg_and').innerHTML=linhasNeg(ng.em_andamento);
 el('neg_fim').innerHTML=linhasNeg(ng.finalizadas);
 el('sla_info').textContent='SLA alvo: '+(ng.sla_alvo_dias||7)+' dias. '+(ng.sla_regra||'');
 el('sla_kp').innerHTML=[['SLA medio',num(k.sla_medio_dias)+' dias',''],['Fora do SLA',num(k.cotacoes_fora_do_sla),(k.cotacoes_fora_do_sla>0?'alerta':'')]].map(function(x){return '<div class="k '+x[2]+'"><span>'+x[0]+'</span><b>'+x[1]+'</b></div>';}).join('');

 // ---- Estrategico ----
 el('spend_donut').innerHTML=donut((est.spend_por_categoria||[]).slice(0,8).map(function(x,i){return {label:x.categoria,valor:x.valor,cor:CORES[i%CORES.length]};}));
 var tf=est.top_fornecedores||[];
 el('top_forn').innerHTML=barras(tf,'fornecedor','valor',moeda);
 el('est_kp').innerHTML=[
  ['Concentracao top 3',(est.concentracao_top3_pct||0)+'%',''],
  ['Ciclo medio RC->OC',num(est.ciclo_medio_rc_oc_dias)+' dias',''],
  ['Taxa aprovacao RC',(est.taxa_aprovacao_rc_pct||0)+'%','good']
 ].map(function(x){return '<div class="k '+x[2]+'"><span>'+x[0]+'</span><b>'+x[1]+'</b></div>';}).join('');
 el('est_funil').innerHTML=funil(est.funil);
}

function mostraErro(msg){
 el('kp').innerHTML='<div class="errbox">Nao foi possivel carregar a Sala de Comando. '+esc(msg||'')+'</div>';
}

function carregarResumo(){
 fetch(URL_T,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'Resumo',ctx:ctx()})}).then(function(r){return r.json();}).then(function(d){
  if(d.ok!=='S'){el('crit').innerHTML='<tr><td colspan="3"><div class="empty">'+esc(d.erro||'Sem dados')+'</div></td></tr>';return;}
  var cr=d.criticos||[];
  el('crit').innerHTML=cr.length?cr.map(function(c){return '<tr><td><span class="tag err">'+esc(c.tipo)+'</span></td><td>'+esc(c.chave)+'</td><td>'+esc(c.detalhe)+'</td></tr>';}).join(''):'<tr><td colspan="3"><div class="empty">Nenhum caso critico. Tudo em dia.</div></td></tr>';
 }).catch(function(){el('crit').innerHTML='<tr><td colspan="3"><div class="empty">Nao foi possivel carregar os casos criticos.</div></td></tr>';});
}

function carregar(){
 el('kp').innerHTML='<div class="loading">Carregando a Sala de Comando...</div>';
 el('crit').innerHTML='<tr><td colspan="3"><div class="empty">Carregando...</div></td></tr>';
 fetch(URL_T,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'Dashboards',dias:PERIODO,ctx:ctx()})}).then(function(r){return r.json();}).then(function(d){
  if(d.ok!=='S'){mostraErro(d.erro||'Falha');return;}
  try{DADOS=JSON.parse(d.dados_json||'{}');}catch(e){DADOS={};}
  render();
  var ag=new Date();el('ts').textContent='Atualizado as '+ag.toTimeString().slice(0,8);
 }).catch(function(e){mostraErro((e&&e.message)||'erro de rede');});
 carregarResumo();
}
window.addEventListener('DOMContentLoaded',function(){selTab('geral');carregar();});
"""


def build_html():
    tpl = """<!DOCTYPE htm>
<html lang="pt-BR">
<head>
<script>@@SHIM@@</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sala de Comando &middot; Nexo</title>
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>@@CSS@@</style>
</head>
<body>
<div class="top">@@LOGO@@<b>Sala de Comando</b><span class="sp"></span>
<div class="seg" id="seg" role="group" aria-label="Periodo">
<button type="button" aria-pressed="false" onclick="setPeriodo(30,this)">30d</button>
<button type="button" aria-pressed="true" onclick="setPeriodo(90,this)">90d</button>
<button type="button" aria-pressed="false" onclick="setPeriodo(365,this)">12m</button>
<button type="button" aria-pressed="false" onclick="setPeriodo(0,this)">Tudo</button>
</div>
<button class="btn" type="button" onclick="carregar()">Atualizar</button>
<small id="ts"></small></div>
<div class="tabs" role="tablist" aria-label="Secoes" onkeydown="tabKey(event)">
<button role="tab" data-tab="geral" aria-selected="true" aria-controls="p_geral" id="t_geral" tabindex="0" onclick="selTab('geral')">Visao geral</button>
<button role="tab" data-tab="uso" aria-selected="false" aria-controls="p_uso" id="t_uso" tabindex="-1" onclick="selTab('uso')">Uso</button>
<button role="tab" data-tab="saving" aria-selected="false" aria-controls="p_saving" id="t_saving" tabindex="-1" onclick="selTab('saving')">Saving</button>
<button role="tab" data-tab="neg" aria-selected="false" aria-controls="p_neg" id="t_neg" tabindex="-1" onclick="selTab('neg')">Negociacoes e SLA</button>
<button role="tab" data-tab="est" aria-selected="false" aria-controls="p_est" id="t_est" tabindex="-1" onclick="selTab('est')">Estrategico</button>
</div>
<div class="wrap">

<section role="tabpanel" data-tab="geral" id="p_geral" aria-labelledby="t_geral" tabindex="0">
<div class="kp" id="kp"></div>
<div class="cols">
<div class="card"><h2>Funil de compras</h2><div class="sub">RC &rarr; Alcada &rarr; RFQ &rarr; OC</div><div id="funilvg"></div></div>
<div class="card"><h2>Insights</h2><div class="sub">Calculados por regra sobre os dados do periodo</div><ul class="ins" id="ins"></ul></div>
</div>
<div class="card full"><h2>Casos criticos</h2><div class="sub">Via acao Resumo (RCs paradas, OCs com erro no ERP)</div><div class="tw"><table><thead><tr><th>Tipo</th><th>Codigo</th><th>Detalhe</th></tr></thead><tbody id="crit"></tbody></table></div></div>
</section>

<section role="tabpanel" data-tab="uso" id="p_uso" aria-labelledby="t_uso" tabindex="0" hidden>
<div class="cols">
<div class="card"><h2>Uso por centro de custo</h2><div class="sub">Valor em RC &middot; top 15</div><div id="uso_cc"></div></div>
<div class="card"><h2>Uso por categoria</h2><div class="sub">Valor em RC &middot; top 15</div><div id="uso_cat"></div></div>
</div>
<div class="card full"><h2>Uso por solicitante</h2><div class="sub">top 15 por volume de RCs</div><div class="tw"><table><thead><tr><th>Solicitante</th><th class="num">RCs</th><th class="num">Valor</th><th>Ultima atividade</th></tr></thead><tbody id="uso_user"></tbody></table></div></div>
</section>

<section role="tabpanel" data-tab="saving" id="p_saving" aria-labelledby="t_saving" tabindex="0" hidden>
<div class="card full"><h2>Saving por cotacao</h2><div class="sub">Fechado = valor negociado da proposta vencedora</div><div class="tw"><table><thead><tr><th>RFQ</th><th>Item</th><th class="num">Estimado</th><th class="num">Fechado</th><th class="num">Saving</th><th class="num">%</th></tr></thead><tbody id="sav_cot"></tbody></table></div><div id="sav_nota"></div></div>
<div class="card full"><h2>Saving por categoria</h2><div class="sub">economia agregada</div><div id="sav_cat"></div></div>
</section>

<section role="tabpanel" data-tab="neg" id="p_neg" aria-labelledby="t_neg" tabindex="0" hidden>
<div class="kp" id="sla_kp"></div>
<div class="card full"><h2>Negociacoes em andamento</h2><div class="tw"><table><thead><tr><th>RFQ</th><th>Item</th><th>Categoria</th><th class="num">Resp./Conv.</th><th class="num">Dias</th><th>SLA</th><th>OC</th></tr></thead><tbody id="neg_and"></tbody></table></div></div>
<div class="card full"><h2>Negociacoes finalizadas</h2><div class="tw"><table><thead><tr><th>RFQ</th><th>Item</th><th>Categoria</th><th class="num">Resp./Conv.</th><th class="num">Dias</th><th>SLA</th><th>OC</th></tr></thead><tbody id="neg_fim"></tbody></table></div><div class="sub" id="sla_info" style="margin-top:10px"></div></div>
</section>

<section role="tabpanel" data-tab="est" id="p_est" aria-labelledby="t_est" tabindex="0" hidden>
<div class="kp" id="est_kp"></div>
<div class="cols">
<div class="card"><h2>Spend por categoria</h2><div class="sub">valor de OC</div><div id="spend_donut"></div></div>
<div class="card"><h2>Top 5 fornecedores</h2><div class="sub">por valor de OC</div><div id="top_forn"></div></div>
</div>
<div class="card full"><h2>Funil e conversao</h2><div id="est_funil"></div></div>
</section>

</div>
<script>@@JS@@</script>
</body>
</html>"""
    return (tpl.replace("@@SHIM@@", SHIM).replace("@@CSS@@", CSS).replace("@@LOGO@@", LOGO)
            .replace("@@JS@@", JS.replace("__URL_T__", URL_T)))


if __name__ == "__main__":
    h = build_html()
    open(r"C:\Users\Bueno\Documents\deskskills\_revisao\dash_page.html", "w", encoding="utf-8").write(h)
    print("HTML gerado:", len(h), "bytes")
