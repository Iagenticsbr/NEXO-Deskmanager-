# -*- coding: utf-8 -*-
"""Front das abas novas da Sala de Comando (8704): Historico de RFQs, Historico de RCs, Historico de Spend.
patch(html) -> html: insercoes ancoradas (cada ancora deve existir exatamente 1x). Nada fora de cp1252."""

CSS = r'''
.hfil{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0 10px}
.hfil input[type=search]{flex:1 1 280px;min-width:200px;padding:8px 12px;border:1px solid var(--line);border-radius:10px;font:inherit;font-size:13px;background:#fff}
.hfil select{padding:8px 10px;border:1px solid var(--line);border-radius:10px;font:inherit;font-size:13px;background:#fff;max-width:230px}
.hfil input:focus-visible,.hfil select:focus-visible{outline:3px solid var(--vibrante);outline-offset:1px}
tr.hrow:hover{background:#F6F8FD}
.lnkb{background:none;border:0;padding:0;font:inherit;font-weight:700;color:var(--vibrante);cursor:pointer;text-align:left}
.lnkb:focus-visible{outline:3px solid var(--vibrante);outline-offset:2px;border-radius:4px}
tr.hdet td{background:#FAFBFE;padding:12px 16px}
.hdet h3{font-size:12px;margin:8px 0 4px;color:var(--mut)}
.hdet table{min-width:0;margin-bottom:6px}
th.hs button{background:none;border:0;font:inherit;text-transform:inherit;letter-spacing:inherit;color:inherit;cursor:pointer;padding:0}
th.hs button:focus-visible{outline:3px solid var(--vibrante);outline-offset:2px}
.tag.warn{background:#FEF6E7;color:var(--warn)}
.hgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;margin-bottom:18px}
.mrow{display:grid;grid-template-columns:62px 1fr 190px;gap:10px;align-items:center;margin:7px 0;font-size:12.5px}
.mrow .bb{display:flex;flex-direction:column;gap:3px}
.mrow .bb i{display:block;height:8px;border-radius:99px}
.mrow .mv{text-align:right;font-variant-numeric:tabular-nums;font-weight:700;line-height:1.3}
.mrow .mv small{display:block;color:var(--faint);font-weight:600;font-size:11px}
.lgd{display:flex;gap:14px;font-size:11.5px;color:var(--mut);margin:2px 0 8px}
.lgd span::before{content:"";display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;background:var(--c)}
'''

TABS = r'''<button role="tab" data-tab="hrfq" aria-selected="false" aria-controls="p_hrfq" id="t_hrfq" tabindex="-1" onclick="selTab('hrfq')">Histórico de RFQs</button>
<button role="tab" data-tab="hrc" aria-selected="false" aria-controls="p_hrc" id="t_hrc" tabindex="-1" onclick="selTab('hrc')">Histórico de RCs</button>
<button role="tab" data-tab="hsp" aria-selected="false" aria-controls="p_hsp" id="t_hsp" tabindex="-1" onclick="selTab('hsp')">Histórico de Spend</button>
'''

PANELS = r'''
<section role="tabpanel" data-tab="hrfq" id="p_hrfq" aria-labelledby="t_hrfq" tabindex="0" hidden>
<div class="kp" id="hr_kp"></div>
<div class="card full"><h2>Histórico de RFQs</h2><div class="sub">Todas as cotações do período, abertas e encerradas. Busque por item, fornecedor, RFQ, RC, solicitante ou categoria; use o código da RFQ para ver propostas e OCs.</div>
<div class="hfil"><input type="search" id="hr_q" placeholder="Buscar por item, fornecedor, RFQ, RC, solicitante ou categoria" aria-label="Buscar no histórico de RFQs" oninput="renderHist()"><select id="hr_s" aria-label="Situação" onchange="renderHist()"><option value="">Todas as situações</option><option value="aberta">Em andamento</option><option value="fechada">Fechadas (aprovadas / OC)</option><option value="cancelada">Canceladas</option></select><select id="hr_c" aria-label="Categoria" onchange="renderHist()"><option value="">Todas as categorias</option></select><button class="btn" type="button" onclick="hCsv('rfq')">Exportar CSV</button></div>
<div class="sub" id="hr_n" aria-live="polite"></div>
<div class="tw"><table><thead id="hr_th"></thead><tbody id="hr_body"></tbody></table></div></div>
</section>

<section role="tabpanel" data-tab="hrc" id="p_hrc" aria-labelledby="t_hrc" tabindex="0" hidden>
<div class="kp" id="hc_kp"></div>
<div class="card full"><h2>Histórico de RCs</h2><div class="sub">Todas as requisições do período, com etapa atual, aprovador e vínculo com RFQ/OC. Use o código da RC para ver os itens.</div>
<div class="hfil"><input type="search" id="hc_q" placeholder="Buscar por item, RC, solicitante, centro de custo, categoria ou aprovador" aria-label="Buscar no histórico de RCs" oninput="renderHist()"><select id="hc_s" aria-label="Situação" onchange="renderHist()"><option value="">Todas as situações</option><option value="andamento">Em andamento</option><option value="concluida">Concluídas (OC emitida)</option><option value="reprovada">Reprovadas</option></select><select id="hc_c" aria-label="Categoria" onchange="renderHist()"><option value="">Todas as categorias</option></select><button class="btn" type="button" onclick="hCsv('rc')">Exportar CSV</button></div>
<div class="sub" id="hc_n" aria-live="polite"></div>
<div class="tw"><table><thead id="hc_th"></thead><tbody id="hc_body"></tbody></table></div></div>
</section>

<section role="tabpanel" data-tab="hsp" id="p_hsp" aria-labelledby="t_hsp" tabindex="0" hidden>
<div class="kp" id="hs_kp"></div>
<div class="card full"><h2>Evolução mensal</h2><div class="sub">Valor solicitado em RCs (não reprovadas) x valor das OCs emitidas, mês a mês.</div><div class="lgd"><span style="--c:#0237FF">Solicitado</span><span style="--c:#009B3A">OCs emitidas</span></div><div id="hs_mes"></div><div class="hfil" style="margin-top:8px"><button class="btn" type="button" onclick="hCsv('mes')">Exportar CSV</button></div></div>
<div class="hgrid">
<div class="card"><h2>Por categoria</h2><div class="sub">solicitado e valor de OC</div><div id="hs_cat"></div><div class="hfil"><button class="btn" type="button" onclick="hCsv('cat')">Exportar CSV</button></div></div>
<div class="card"><h2>Por fornecedor</h2><div class="sub">valor das OCs emitidas</div><div id="hs_forn"></div><div class="hfil"><button class="btn" type="button" onclick="hCsv('forn')">Exportar CSV</button></div></div>
<div class="card"><h2>Por centro de custo</h2><div class="sub">valor solicitado</div><div id="hs_cc"></div><div class="hfil"><button class="btn" type="button" onclick="hCsv('cc')">Exportar CSV</button></div></div>
</div>
<div class="card full"><h2>Livro de OCs</h2><div class="sub">Todas as ordens de compra do período.</div>
<div class="hfil"><input type="search" id="hs_q" placeholder="Buscar por OC, RFQ, RC, item ou fornecedor" aria-label="Buscar no livro de OCs" oninput="renderHist()"><button class="btn" type="button" onclick="hCsv('oc')">Exportar CSV</button></div>
<div class="sub" id="hs_n" aria-live="polite"></div>
<div class="tw"><table><thead id="hs_th"></thead><tbody id="hs_body"></tbody></table></div></div>
</section>
'''

JS = r'''
/* ===== Históricos (RFQs, RCs, Spend) ===== */
var HIST=null,HIST_P=-1,HLOAD=false;
var HS={rfq:{sk:'criada',dir:-1,open:{}},rc:{sk:'data',dir:-1,open:{}},oc:{sk:'data',dir:-1}};
function histAtiva(){var t=document.querySelector('[role=tab][aria-selected=true]');return !!t&&(t.dataset.tab==='hrfq'||t.dataset.tab==='hrc'||t.dataset.tab==='hsp');}
function dbr(s){s=String(s||'');var m=/^(\d{4})-(\d{2})-(\d{2})/.exec(s);return m?m[3]+'/'+m[2]+'/'+m[1]:(s||'-');}
function mesbr(s){var m=/^(\d{4})-(\d{2})/.exec(String(s||''));var N=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];return m?N[Number(m[2])-1]+'/'+m[1]:s;}
function txt(v){return String(v==null?'':v).toLowerCase();}
function kpis(box,arr){el(box).innerHTML=arr.map(function(x){return '<div class="k '+(x[2]||'')+'"><span>'+x[0]+'</span><b>'+x[1]+'</b></div>';}).join('');}
function histErro(msg){var m='<div class="errbox">Não foi possível carregar o histórico. '+esc(msg||'')+'</div>';['hr_kp','hc_kp','hs_kp'].forEach(function(i){el(i).innerHTML=m;});['hr_body','hc_body','hs_body'].forEach(function(i){el(i).innerHTML='';});}
function carregarHist(force){
 if(HIST&&HIST_P===PERIODO&&!force){renderHist();return;}
 if(HLOAD)return;HLOAD=true;
 ['hr_kp','hc_kp','hs_kp'].forEach(function(i){el(i).innerHTML='<div class="loading">Carregando o histórico...</div>';});
 fetch(URL_T,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'Historicos',dias:PERIODO,ctx:ctx()})}).then(function(r){return r.json();}).then(function(d){
  HLOAD=false;
  if(d.ok!=='S'){histErro(d.erro||'Falha');return;}
  try{HIST=JSON.parse(d.dados_json||'{}');}catch(e){HIST=null;histErro('Resposta inválida');return;}
  HIST_P=PERIODO;preencherCats();renderHist();
  if(HIST_P!==PERIODO)carregarHist(true);
 }).catch(function(e){HLOAD=false;histErro((e&&e.message)||'erro de rede');});
}
function preencherCats(){
 [['hr_c',HIST.rfqs],['hc_c',HIST.rcs]].forEach(function(p){var s=el(p[0]),cur=s.value,seen={},o='<option value="">Todas as categorias</option>';
  p[1].forEach(function(r){var c=r.categoria||'';if(c&&!seen[c]){seen[c]=1;}});
  Object.keys(seen).sort().forEach(function(c){o+='<option value="'+esc(c)+'">'+esc(c)+'</option>';});
  s.innerHTML=o;s.value=cur;});
}
var HCOLS={
 rfq:[{k:'rfq',t:'RFQ',link:1},{k:'item',t:'Item'},{k:'categoria',t:'Categoria'},{k:'solicitante',t:'Solicitante'},{k:'situacao',t:'Situação',tag:1},{k:'criada',t:'Criada',date:1},{k:'dias',t:'Dias',num:1},{k:'resp',t:'Resp./Conv.',num:1,sk:'respondidos'},{k:'estimado',t:'Estimado',num:1,money:1},{k:'valor_oc',t:'OC',num:1,money:1}],
 rc:[{k:'rc',t:'RC',link:1},{k:'item',t:'Item'},{k:'categoria',t:'Categoria'},{k:'solicitante',t:'Solicitante'},{k:'cc',t:'Centro de custo'},{k:'etapa',t:'Etapa',tag:1},{k:'data',t:'Abertura',date:1},{k:'valor',t:'Valor',num:1,money:1}],
 oc:[{k:'oc',t:'OC'},{k:'rfq',t:'RFQ'},{k:'rc',t:'RC'},{k:'item',t:'Item'},{k:'fornecedor',t:'Fornecedor'},{k:'status',t:'Status'},{k:'data',t:'Data',date:1},{k:'valor',t:'Valor',num:1,money:1}]
};
function tomTag(g){return (g==='fechada'||g==='concluida')?'ok':(g==='cancelada'||g==='reprovada')?'err':'warn';}
function cmp(k,dir){return function(a,b){var x=a[k],y=b[k];var nx=Number(x),ny=Number(y);if(x!==''&&y!==''&&!isNaN(nx)&&!isNaN(ny)){x=nx;y=ny;}else{x=txt(x);y=txt(y);}return x<y?-dir:x>y?dir:0;};}
function thHtml(id,cols,st){el(id).innerHTML='<tr>'+cols.map(function(c){var on=st.sk===(c.sk||c.k);return '<th class="hs'+(c.num?' num':'')+'" aria-sort="'+(on?(st.dir>0?'ascending':'descending'):'none')+'"><button type="button" onclick="hSort(\''+id+'\',\''+(c.sk||c.k)+'\')">'+esc(c.t)+(on?(st.dir>0?' &uarr;':' &darr;'):'')+'</button></th>';}).join('')+'</tr>';}
var THMAP={hr_th:'rfq',hc_th:'rc',hs_th:'oc'};
function hSort(id,k){var s=HS[THMAP[id]];if(s.sk===k)s.dir=-s.dir;else{s.sk=k;s.dir=1;}renderHist();}
function celula(c,r){var v=r[c.k];
 if(c.k==='resp')return r.respondidos+'/'+r.convidados;
 if(c.money)return v===''||v==null||Number(v)===0?'-':moeda(v);
 if(c.date)return dbr(v);
 if(c.tag)return '<span class="tag '+tomTag(r.grupo)+'">'+esc(v)+'</span>';
 if(c.num)return v===''||v==null?'-':num(v);
 return esc(v==null||v===''?'-':v);}
function linhasTab(tipo,rows,cols,bodyId,st,detFn){
 var h='';
 rows.forEach(function(r){
  var open=st.open&&st.open[r._i];
  h+='<tr class="hrow" data-i="'+r._i+'">'+cols.map(function(c,j){var v=celula(c,r);if(c.link&&detFn)v='<button type="button" class="lnkb" aria-expanded="'+(open?'true':'false')+'" data-i="'+r._i+'">'+esc(r[c.k])+'</button>';return '<td'+(c.num?' class="num"':'')+'>'+v+'</td>';}).join('')+'</tr>';
  if(open&&detFn)h+='<tr class="hdet"><td colspan="'+cols.length+'">'+detFn(r)+'</td></tr>';
 });
 el(bodyId).innerHTML=h||'<tr><td colspan="'+cols.length+'"><div class="empty">Nada encontrado com estes filtros.</div></td></tr>';
}
function detRfq(r){
 var h='<div><b>'+esc(r.rfq)+'</b> &middot; RC '+esc(r.rc)+' &middot; '+r.linhas+' linha(s) &middot; status: '+esc(r.status||'-')+(r.necessidade?' &middot; necessário até '+dbr(r.necessidade):'')+'</div>';
 h+='<h3>Fornecedores</h3><div>'+((r.fornecedores&&r.fornecedores.length)?r.fornecedores.map(esc).join(', '):'Nenhum convite registrado.')+((r.vencedor&&r.vencedor.length)?' &middot; vencedor: <b>'+r.vencedor.map(esc).join(', ')+'</b>':'')+'</div>';
 h+='<h3>Propostas</h3>'+((r.props&&r.props.length)?'<table><thead><tr><th>Fornecedor</th><th class="num">Preço</th><th>Prazo</th><th>Condição</th><th>Status</th><th>Data</th></tr></thead><tbody>'+r.props.map(function(p){return '<tr><td>'+esc(p.fornecedor)+'</td><td class="num">'+moeda(p.preco)+'</td><td>'+esc(p.prazo||'-')+'</td><td>'+esc(p.cond||'-')+'</td><td>'+esc(p.status||'-')+'</td><td>'+dbr(p.data)+'</td></tr>';}).join('')+'</tbody></table>':'<div class="sub">Sem propostas.</div>');
 h+='<h3>Ordens de compra</h3>'+((r.ocs&&r.ocs.length)?'<table><thead><tr><th>OC</th><th>Fornecedor</th><th>Status</th><th>Data</th><th class="num">Valor</th></tr></thead><tbody>'+r.ocs.map(function(o){return '<tr><td>'+esc(o.oc)+'</td><td>'+esc(o.fornecedor)+'</td><td>'+esc(o.status)+'</td><td>'+dbr(o.data)+'</td><td class="num">'+moeda(o.valor)+'</td></tr>';}).join('')+'</tbody></table>':'<div class="sub">Sem OC emitida.</div>');
 if(r.saving!==''&&r.saving!=null)h+='<div class="sub">Economia frente ao estimado: <b>'+moeda(r.saving)+'</b></div>';
 return h;}
function detRc(r){
 var h='<div><b>'+esc(r.rc)+'</b> &middot; pacote '+esc(r.pacote)+' &middot; urgência: '+esc(r.urgencia||'-')+' &middot; necessário até '+dbr(r.necessidade)+' &middot; aprovador: '+esc(r.aprovador||'-')+' &middot; status: '+esc(r.status||'-')+'</div>';
 h+='<h3>Itens</h3><table><thead><tr><th>Item</th><th class="num">Qtd</th><th>Un.</th><th class="num">Valor</th></tr></thead><tbody>'+(r.itens_det||[]).map(function(i){return '<tr><td>'+esc(i.item)+'</td><td class="num">'+esc(i.qtd)+'</td><td>'+esc(i.un)+'</td><td class="num">'+moeda(i.valor)+'</td></tr>';}).join('')+'</tbody></table>';
 h+='<div class="sub">Cotações: '+((r.rfq&&r.rfq.length)?r.rfq.map(esc).join(', '):'nenhuma')+' &middot; OCs: '+((r.oc&&r.oc.length)?r.oc.map(esc).join(', '):'nenhuma')+'</div>';
 return h;}
function filtrar(rows,q,sit,cat,campos){
 q=txt(q).trim();
 return rows.filter(function(r){
  if(sit&&r.grupo!==sit)return false;
  if(cat&&r.categoria!==cat)return false;
  if(q){var alvo=campos(r).map(txt).join(' ');if(alvo.indexOf(q)<0)return false;}
  return true;});}
var VIS={rfq:[],rc:[],oc:[]};
function renderHist(){
 if(!HIST)return;
 var rf=HIST.rfqs.map(function(r,i){r._i=i;return r;}),rc=HIST.rcs.map(function(r,i){r._i=i;return r;});
 // RFQs
 var a=filtrar(rf,el('hr_q').value,el('hr_s').value,el('hr_c').value,function(r){return [r.rfq,r.rc,r.item,r.categoria,r.solicitante,r.situacao,(r.fornecedores||[]).join(' '),(r.vencedor||[]).join(' ')];});
 a.sort(cmp(HS.rfq.sk,HS.rfq.dir));VIS.rfq=a;
 var fech=rf.filter(function(r){return r.grupo==='fechada';}),dm=fech.filter(function(r){return r.dias!=='';});
 kpis('hr_kp',[['RFQs no período',num(rf.length),''],['Em andamento',num(rf.filter(function(r){return r.grupo==='aberta';}).length),''],['Fechadas',num(fech.length),'good'],['Canceladas',num(rf.filter(function(r){return r.grupo==='cancelada';}).length),''],['Tempo médio (fechadas)',dm.length?num(Math.round(dm.reduce(function(s,r){return s+Number(r.dias||0);},0)/dm.length*10)/10)+' dias':'-','']]);
 thHtml('hr_th',HCOLS.rfq,HS.rfq);linhasTab('rfq',a,HCOLS.rfq,'hr_body',HS.rfq,detRfq);
 el('hr_n').textContent=a.length+' de '+rf.length+' RFQ(s)';
 // RCs
 var b=filtrar(rc,el('hc_q').value,el('hc_s').value,el('hc_c').value,function(r){return [r.rc,r.pacote,r.item,r.categoria,r.solicitante,r.cc,r.etapa,r.aprovador,(r.rfq||[]).join(' '),(r.oc||[]).join(' ')].concat((r.itens_det||[]).map(function(i){return i.item;}));});
 b.sort(cmp(HS.rc.sk,HS.rc.dir));VIS.rc=b;
 kpis('hc_kp',[['RCs no período',num(rc.length),''],['Em andamento',num(rc.filter(function(r){return r.grupo==='andamento';}).length),''],['Concluídas (OC)',num(rc.filter(function(r){return r.grupo==='concluida';}).length),'good'],['Reprovadas',num(rc.filter(function(r){return r.grupo==='reprovada';}).length),''],['Valor solicitado',moeda(rc.filter(function(r){return r.grupo!=='reprovada';}).reduce(function(s,r){return s+Number(r.valor||0);},0)),'']]);
 thHtml('hc_th',HCOLS.rc,HS.rc);linhasTab('rc',b,HCOLS.rc,'hc_body',HS.rc,detRc);
 el('hc_n').textContent=b.length+' de '+rc.length+' RC(s)';
 // Spend
 var sp=HIST.spend||{},k=sp.kpis||{};
 kpis('hs_kp',[['Total solicitado',moeda(k.solicitado),''],['Valor em OCs',moeda(k.valor_oc),'good'],['Comprado / solicitado',(k.comprado_pct||0)+'%',''],['RCs (sem reprovadas)',num(k.rcs),''],['OCs emitidas',num(k.ocs),''],['Ticket médio',moeda(k.ticket_medio),'']]);
 var meses=sp.por_mes||[],mx=1;meses.forEach(function(m){mx=Math.max(mx,m.solicitado||0,m.valor_oc||0);});
 el('hs_mes').innerHTML=meses.length?meses.map(function(m,i){var ant=i>0?meses[i-1].solicitado:0,var_=ant>0?Math.round((m.solicitado-ant)/ant*100):null;
  return '<div class="mrow"><span>'+mesbr(m.mes)+'</span><span class="bb"><i style="width:'+Math.max(2,Math.round((m.solicitado||0)/mx*100))+'%;background:#0237FF" title="Solicitado: '+moeda(m.solicitado)+'"></i><i style="width:'+Math.max(2,Math.round((m.valor_oc||0)/mx*100))+'%;background:#009B3A" title="OCs: '+moeda(m.valor_oc)+'"></i></span><span class="mv">'+moeda(m.solicitado)+'<small>OC '+moeda(m.valor_oc)+(var_==null?'':' &middot; '+(var_>0?'+':'')+var_+'% vs mês ant.')+'</small></span></div>';}).join(''):'<div class="empty">Sem movimento no período.</div>';
 el('hs_cat').innerHTML=barras((sp.por_categoria||[]).slice(0,12),'categoria','solicitado',moeda);
 el('hs_forn').innerHTML=barras((sp.por_fornecedor||[]).slice(0,12),'fornecedor','valor_oc',moeda);
 el('hs_cc').innerHTML=barras((sp.por_cc||[]).slice(0,12),'cc','solicitado',moeda);
 var oc=(sp.ocs||[]).map(function(r,i){r._i=i;return r;});
 var c=filtrar(oc,el('hs_q').value,'','',function(r){return [r.oc,r.rfq,r.rc,r.item,r.fornecedor,r.status];});
 c.sort(cmp(HS.oc.sk,HS.oc.dir));VIS.oc=c;
 thHtml('hs_th',HCOLS.oc,HS.oc);linhasTab('oc',c,HCOLS.oc,'hs_body',HS.oc,null);
 el('hs_n').textContent=c.length+' de '+oc.length+' OC(s)';
}
function toggleDet(e){var t=e.target.closest?e.target.closest('tr.hrow'):null;if(!t)return;var tb=t.parentNode.id,tipo=tb==='hr_body'?'rfq':tb==='hc_body'?'rc':null;if(!tipo)return;var i=t.getAttribute('data-i');HS[tipo].open[i]=!HS[tipo].open[i];renderHist();}
function csvCel(v){v=String(v==null?'':v).replace(/"/g,'""');return '"'+v+'"';}
function hCsv(que){
 if(!HIST)return;var sp=HIST.spend||{},cab,lin,nome;
 function n2(v){return v===''||v==null?'':String(Number(v).toFixed(2)).replace('.',',');}
 if(que==='rfq'){nome='historico_rfqs';cab=['RFQ','RC','Item','Categoria','Solicitante','Situação','Status','Criada','Dias','Convidados','Respondidos','Propostas','Fornecedores','Vencedor','Estimado','Valor OC','Economia'];lin=VIS.rfq.map(function(r){return [r.rfq,r.rc,r.item,r.categoria,r.solicitante,r.situacao,r.status,dbr(r.criada),r.dias,r.convidados,r.respondidos,r.propostas,(r.fornecedores||[]).join(' | '),(r.vencedor||[]).join(' | '),n2(r.estimado),n2(r.valor_oc),n2(r.saving)];});}
 else if(que==='rc'){nome='historico_rcs';cab=['RC','Pacote','Item','Itens','Categoria','Solicitante','Centro de custo','Urgência','Status','Etapa','Aprovador','Valor','Abertura','Necessidade','RFQs','OCs'];lin=VIS.rc.map(function(r){return [r.rc,r.pacote,r.item,r.itens,r.categoria,r.solicitante,r.cc,r.urgencia,r.status,r.etapa,r.aprovador,n2(r.valor),dbr(r.data),dbr(r.necessidade),(r.rfq||[]).join(' | '),(r.oc||[]).join(' | ')];});}
 else if(que==='oc'){nome='livro_de_ocs';cab=['OC','RFQ','RC','Item','Fornecedor','Status','Data','Valor'];lin=VIS.oc.map(function(r){return [r.oc,r.rfq,r.rc,r.item,r.fornecedor,r.status,dbr(r.data),n2(r.valor)];});}
 else if(que==='mes'){nome='spend_mensal';cab=['Mês','RCs','Solicitado','OCs','Valor OC'];lin=(sp.por_mes||[]).map(function(m){return [mesbr(m.mes),m.rcs,n2(m.solicitado),m.ocs,n2(m.valor_oc)];});}
 else if(que==='cat'){nome='spend_por_categoria';cab=['Categoria','RCs','Solicitado','OCs','Valor OC'];lin=(sp.por_categoria||[]).map(function(m){return [m.categoria,m.rcs,n2(m.solicitado),m.ocs,n2(m.valor_oc)];});}
 else if(que==='forn'){nome='spend_por_fornecedor';cab=['Fornecedor','OCs','Valor OC','Última OC'];lin=(sp.por_fornecedor||[]).map(function(m){return [m.fornecedor,m.ocs,n2(m.valor_oc),dbr(m.ultima)];});}
 else if(que==='cc'){nome='spend_por_centro_de_custo';cab=['Centro de custo','RCs','Solicitado'];lin=(sp.por_cc||[]).map(function(m){return [m.cc,m.rcs,n2(m.solicitado)];});}
 else return;
 var s='\ufeff'+[cab].concat(lin).map(function(l){return l.map(csvCel).join(';');}).join('\r\n');
 try{var bl=new Blob([s],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');a.href=URL.createObjectURL(bl);a.download=nome+'.csv';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},500);}catch(e){}
}
document.addEventListener('click',function(e){if(e.target.closest&&(e.target.closest('#hr_body')||e.target.closest('#hc_body')))toggleDet(e);});
'''


def _once(html, anchor):
    assert html.count(anchor) == 1, "ancora nao unica (%d): %r" % (html.count(anchor), anchor[:70])


def patch(html):
    assert "hrfq" not in html, "abas de historico ja aplicadas"
    a = "</style>"
    _once(html, a)
    html = html.replace(a, CSS + a, 1)
    a = '<button role="tab" data-tab="est" aria-selected="false" aria-controls="p_est" id="t_est" tabindex="-1" onclick="selTab(\'est\')">Estratégico</button>\n'
    _once(html, a)
    html = html.replace(a, a + TABS, 1)
    a = '\n</div>\n<script>\nvar URL_T='
    _once(html, a)
    html = html.replace(a, PANELS + a, 1)
    a = "ps[j].hidden=ps[j].dataset.tab!==name;}\n}"
    _once(html, a)
    html = html.replace(a, "ps[j].hidden=ps[j].dataset.tab!==name;}\n if(name==='hrfq'||name==='hrc'||name==='hsp'){carregarHist(false);}\n}", 1)
    a = "function setPeriodo(d,btn){PERIODO=d;"
    _once(html, a)
    html = html.replace(a, "function setPeriodo(d,btn){PERIODO=d;HIST=null;", 1)
    a = "function carregar(){\n"
    _once(html, a)
    html = html.replace(a, "function carregar(){\n if(histAtiva()){carregarHist(true);}\n", 1)
    a = "window.addEventListener('DOMContentLoaded'"
    _once(html, a)
    html = html.replace(a, JS + "\n" + a, 1)
    html.encode("cp1252")  # a plataforma grava em cp1252
    return html


if __name__ == "__main__":
    h = open("live/8704_page_0810.html", encoding="utf-8").read()
    n = patch(h)
    open("live/8704_page_new.html", "w", encoding="utf-8").write(n)
    print("ok", len(h), "->", len(n))
