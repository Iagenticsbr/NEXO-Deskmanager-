# -*- coding: utf-8 -*-
"""Gera o PARSE_Page_Html novo (8543): nova aba "Visao geral" do painel do gestor (IAG-316).

Muda so a aba Visao geral (e o envio dos filtros no carregar). As outras abas ficam iguais.
Regras da plataforma: texto em cp1252 (simbolos fora disso vao como entidade HTML) e sem "{{".
uso: python patch_front.py -> novo/PARSE_Page_Html.txt
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "live", "PARSE_Page_Html.txt"), encoding="utf-8").read()


def troca(antigo, novo, n=1):
    global src
    assert src.count(antigo) == n, ("ancora", src.count(antigo), antigo[:80])
    src = src.replace(antigo, novo)


# ---------- CSS ----------
CSS = r"""
.gbar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px}
.gbar label{font-size:12px;color:var(--mut);font-weight:600;display:flex;align-items:center;gap:6px}
.gbar select{padding:7px 10px;border:1px solid var(--line);border-radius:10px;font:inherit;font-size:12.5px;background:#fff;max-width:220px}
.gbar .sp{margin-left:auto}
.gper{font-size:12px;color:var(--faint)}
.kp.g8{grid-template-columns:repeat(4,minmax(0,1fr))}
.k2{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px 16px 10px;position:relative;border-top:4px solid var(--line)}
.k2.ok{border-top-color:var(--ok)}.k2.warn{border-top-color:var(--warn)}.k2.err{border-top-color:var(--err)}
.k2 .kh{display:flex;justify-content:space-between;gap:8px;font-size:11.5px;color:var(--mut);font-weight:600}
.k2 b{display:block;font-size:25px;font-weight:800;letter-spacing:-.02em;margin-top:2px;overflow-wrap:anywhere}
.k2 .kx{font-size:11.5px;color:var(--mut);min-height:16px}
.k2 .kv{font-size:12px;font-weight:700;margin-top:4px}
.k2 .kv.bom{color:var(--ok)}.k2 .kv.ruim{color:var(--err)}.k2 .kv.neutro{color:var(--faint);font-weight:600}
.k2 .km{font-size:11px;color:var(--faint);margin-top:2px}
.k2 svg.spk{display:block;width:100%;height:26px;margin-top:6px}
.st{font-size:10.5px;font-weight:700;padding:1px 8px;border-radius:99px;background:var(--cinza);color:var(--faint);white-space:nowrap}
.st.ok{background:#E6F6EC;color:var(--ok)}.st.warn{background:#FEF6E7;color:var(--warn)}.st.err{background:#FDEBEC;color:var(--err)}
.cols .tw table.tc{min-width:420px}
table.tc td.num{white-space:nowrap}
.h3{font-size:13px;font-weight:700;margin:14px 0 4px}
.mbars{display:flex;align-items:flex-end;gap:6px;height:170px;padding-top:8px}
.mbars .mb{flex:1;display:flex;flex-direction:column;align-items:center;gap:4px;height:100%;justify-content:flex-end}
.mbars .mb i{display:block;width:100%;background:var(--vibrante);border-radius:6px 6px 2px 2px;min-height:2px}
.mbars .mb.cur i{background:#6C66F3}
.mbars .mb small{font-size:10px;color:var(--faint);white-space:nowrap}
.metanote{color:var(--faint);font-size:11.5px;margin:-6px 0 18px}
@media(max-width:1000px){.kp.g8{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""
troca("</style>", CSS + "</style>")

# ---------- HTML da aba Visao geral ----------
ini = src.index('<section role="tabpanel" data-tab="geral"')
fim = src.index("</section>", ini) + len("</section>")
GERAL = """<section role="tabpanel" data-tab="geral" id="p_geral" aria-labelledby="t_geral" tabindex="0">
<div class="gbar">
<label for="f_cat">Categoria <select id="f_cat" onchange="setFiltro()"><option value="">Todas</option></select></label>
<label for="f_comp">Comprador <select id="f_comp" onchange="setFiltro()"><option value="">Todos</option></select></label>
<span class="gper" id="gper"></span>
<span class="sp"></span>
<button class="btn" type="button" id="btnrep" onclick="baixarReport()">Baixar report da reuni&atilde;o (PDF)</button>
</div>
<div class="kp g8" id="kp"></div>
<div class="metanote" id="metanote"></div>
<div class="cols">
<div class="card"><h2>Precisa de decis&atilde;o</h2><div class="sub" id="pend_sub">Itens parados hoje, com respons&aacute;vel</div><div class="tw"><table class="tc"><thead><tr><th>Tipo</th><th>C&oacute;digo</th><th>Item</th><th>Respons&aacute;vel</th><th class="num">Dias</th></tr></thead><tbody id="pend"></tbody></table></div></div>
<div class="card"><h2>Evolu&ccedil;&atilde;o mensal</h2><div class="sub">Valor em OC por m&ecirc;s &middot; &uacute;ltimos 12 meses</div><div id="mensal"></div></div>
</div>
<div class="cols">
<div class="card"><h2>Equipe</h2><div class="sub">Por comprador &middot; cota&ccedil;&otilde;es criadas no per&iacute;odo</div><div class="tw"><table class="tc"><thead><tr><th>Comprador</th><th class="num">Abertas</th><th class="num">Atrasadas</th><th class="num">Conclu&iacute;das</th><th class="num">No SLA</th><th class="num">Ciclo</th><th class="num">Saving</th></tr></thead><tbody id="equipe"></tbody></table></div></div>
<div class="card"><h2>Onde vai o dinheiro</h2><div class="sub" id="din_sub">Valor em OC no per&iacute;odo, por categoria</div><div id="din_cat"></div><div class="h3">Top 5 fornecedores</div><div id="din_forn"></div></div>
</div>
<div class="cols">
<div class="card"><h2>Funil de compras</h2><div class="sub">RCs abertas no per&iacute;odo e at&eacute; onde chegaram &middot; % = convers&atilde;o da etapa anterior</div><div id="funilvg"></div></div>
<div class="card"><h2>Insights</h2><div class="sub">Calculados por regra sobre os dados do per&iacute;odo</div><ul class="ins" id="ins"></ul></div>
</div>
</section>"""
src = src[:ini] + GERAL + src[fim:]

# ---------- render: troca os 8 cards antigos pelo painel do gestor ----------
a = src.index(" // ---- Visao geral ----")
z = src.index(" var est=d.estrategico||{};", a)
src = src[:a] + " // ---- Visao geral (painel do gestor) ----\n renderGestor(d);\n" + src[z:]

# ---------- carregar: envia filtros; pendencias vem do Dashboards ----------
troca("body:JSON.stringify({acao:'Dashboards',dias:PERIODO,ctx:ctx()})",
      "body:JSON.stringify({acao:'Dashboards',dias:PERIODO,categoria:FCAT,comprador:FCOMP,ctx:ctx()})")
troca(" el('crit').innerHTML='<tr><td colspan=\"3\"><div class=\"empty\">Carregando...</div></td></tr>';\n", "")
troca(" carregarResumo();\n}", "}")

# ---------- JS novo ----------
JS = r"""/* ===== Painel do gestor (IAG-316) ===== */
var FCAT='',FCOMP='';
var KDEF=[
 {id:'valor_oc',t:'Valor comprado (OC)',f:'moeda',bom:1,x:function(a){return num(a.ocs)+' OCs no per&iacute;odo';}},
 {id:'saving_pct',t:'Saving realizado',f:'pct',bom:1,x:function(a){return moeda(a.saving);}},
 {id:'sob_gestao_pct',t:'Spend sob gest&atilde;o',f:'pct',bom:1,x:function(){return 'OC com 2+ propostas';}},
 {id:'fora_processo_pct',t:'Compras fora do processo',f:'pct',bom:-1,x:function(){return 'OC sem RC ou sem cota&ccedil;&atilde;o';}},
 {id:'ciclo_dias',t:'Ciclo RC &rarr; OC',f:'dias',bom:-1,x:function(){return 'm&eacute;dia do per&iacute;odo';}},
 {id:'sla_pct',t:'Cota&ccedil;&otilde;es no SLA',f:'pct',bom:1,x:function(){return 'SLA de '+((DADOS.gestor||{}).sla_alvo_dias||7)+' dias';}},
 {id:'backlog',t:'Backlog em aberto',f:'num',bom:-1,meta:'backlog_atrasado',x:function(a){return num(a.backlog_rc)+' RCs &middot; '+num(a.backlog_rfq)+' cota&ccedil;&otilde;es';}},
 {id:'aprovacao_pct',t:'Aprova&ccedil;&atilde;o de RC',f:'pct',bom:1,x:function(){return 'aprovadas / decididas';}}
];
function fmtK(v,f){if(v==null)return '&ndash;';if(f==='moeda')return moeda(v);if(f==='pct')return String(v).replace('.',',')+'%';if(f==='dias')return String(v).replace('.',',')+' dias';return num(v);}
function stMeta(v,m){
 if(!m||v==null)return '';var alvo=Number(m[0]),tipo=m[1];
 if(tipo==='min'){if(v>=alvo)return 'ok';if(v>=alvo*0.9)return 'warn';return 'err';}
 if(v<=alvo)return 'ok';if(v<=alvo*1.2||v<=alvo+2)return 'warn';return 'err';
}
function txtMeta(m,f){if(!m)return 'sem meta';return 'meta '+(m[1]==='min'?'&ge; ':'&le; ')+fmtK(m[0],f==='moeda'?'moeda':(f==='num'?'num':f));}
var ST_TXT={ok:'na meta',warn:'aten&ccedil;&atilde;o',err:'fora da meta'};
function variacao(id,f,bom){
 var g=DADOS.gestor||{},a=(g.atual||{})[id],p=g.anterior?g.anterior[id]:null;
 if(!g.anterior)return {h:'sem compara&ccedil;&atilde;o (per&iacute;odo: tudo)',c:'neutro',s:0};
 if(id==='backlog')return {h:'situa&ccedil;&atilde;o de hoje',c:'neutro',s:0};
 if(a==null||p==null)return {h:'sem dado no per&iacute;odo anterior',c:'neutro',s:0};
 var dlt,txt;
 if(f==='pct'){dlt=a-p;txt=(dlt>0?'+':'')+dlt.toFixed(1).replace('.',',')+' p.p.';}
 else{if(p===0){if(a===0)return {h:'igual ao anterior',c:'neutro',s:0};dlt=a;txt='novo';}else{dlt=(a-p)/Math.abs(p)*100;txt=(dlt>0?'+':'')+dlt.toFixed(0)+'%';}}
 if(Math.abs(dlt)<0.05)return {h:'igual ao anterior',c:'neutro',s:0};
 var seta=dlt>0?'&#9650; ':'&#9660; ',bomx=(dlt>0?1:-1)*bom;
 return {h:seta+txt+' vs anterior ('+fmtK(p,f)+')',c:bomx>0?'bom':'ruim',s:bomx};
}
function spark(id){
 var m=(DADOS.gestor||{}).mensal||[];var vs=m.map(function(x){return x[id];});
 var ok=vs.filter(function(v){return v!=null;});if(ok.length<2)return '';
 var mn=Math.min.apply(null,ok),mx=Math.max.apply(null,ok),rg=(mx-mn)||1,pts=[];
 vs.forEach(function(v,i){if(v!=null)pts.push((i*100/(vs.length-1)).toFixed(1)+','+(22-(v-mn)/rg*20).toFixed(1));});
 return '<svg class="spk" viewBox="0 0 100 24" preserveAspectRatio="none" aria-hidden="true"><polyline fill="none" stroke="#0237FF" stroke-width="1.6" vector-effect="non-scaling-stroke" points="'+pts.join(' ')+'"/></svg>';
}
function kpiLinhas(){
 var g=DADOS.gestor||{},a=g.atual||{},M=g.metas||{};
 return KDEF.map(function(k){var mk=k.meta||k.id,m=M[mk],vm=(k.meta?a[k.meta]:a[k.id]);var st=stMeta(vm,m);var va=variacao(k.id,k.f,k.bom);
  return {k:k,v:a[k.id],m:m,st:st,va:va,a:a};});
}
function renderGestor(d){
 var g=d.gestor;
 if(!g){el('kp').innerHTML='<div class="errbox">Painel do gestor indispon&iacute;vel nesta vers&atilde;o do servidor.</div>';return;}
 var per=g.periodo||{};
 el('gper').innerHTML=per.ini?('Per&iacute;odo '+dbr(per.ini)+' a '+dbr(per.fim)+' &middot; comparado com '+dbr(per.ant_ini)+' a '+dbr(per.ant_fim)):'Per&iacute;odo: tudo &middot; sem compara&ccedil;&atilde;o';
 fillSel('f_cat',(g.opcoes||{}).categorias||[],FCAT,'Todas');
 fillSel('f_comp',(g.opcoes||{}).compradores||[],FCOMP,'Todos');
 el('kp').innerHTML=kpiLinhas().map(function(L){var k=L.k;
  var meta=k.meta?('atrasados: '+num(L.a[k.meta])+' &middot; '+txtMeta(L.m,'num')):txtMeta(L.m,k.f);
  return '<div class="k2 '+L.st+'"><div class="kh"><span>'+k.t+'</span>'+(L.st?'<span class="st '+L.st+'">'+ST_TXT[L.st]+'</span>':'')+'</div><b>'+fmtK(L.v,k.f)+'</b><div class="kx">'+k.x(L.a)+'</div><div class="kv '+L.va.c+'">'+L.va.h+'</div><div class="km">'+meta+'</div>'+(k.id==='backlog'?'':spark(k.id))+'</div>';}).join('');
 el('metanote').innerHTML=(g.metas_origem==='config'?'Metas configuradas pelo time.':'Metas padr&atilde;o, ainda a definir com o time.')+' &ldquo;&ndash;&rdquo; = sem dado no per&iacute;odo. Filtros valem para todas as abas, exceto os Hist&oacute;ricos.';
 var pd=g.pendencias||[];
 el('pend_sub').innerHTML='Itens parados hoje, com respons&aacute;vel &middot; '+num(g.pendencias_total||0)+' no total'+((g.pendencias_total||0)>pd.length?' (mostrando '+pd.length+')':'');
 el('pend').innerHTML=pd.length?pd.slice(0,12).map(function(x){return '<tr><td><span class="tag '+(x.dias>14?'err':'')+'">'+esc(x.tipo)+'</span></td><td>'+esc(x.codigo)+'</td><td>'+esc(x.item)+'</td><td>'+esc(x.responsavel)+'</td><td class="num">'+num(x.dias)+'</td></tr>';}).join(''):'<tr><td colspan="5"><div class="empty">Nada parado. Tudo em dia.</div></td></tr>';
 el('mensal').innerHTML=mbars(g.mensal||[]);
 var eq=g.equipe||[];
 el('equipe').innerHTML=eq.length?eq.map(function(e){return '<tr><td>'+esc(e.comprador)+'</td><td class="num">'+num(e.abertas)+'</td><td class="num">'+(e.atrasadas?'<span class="tag err">'+num(e.atrasadas)+'</span>':'0')+'</td><td class="num">'+num(e.concluidas)+'</td><td class="num">'+fmtK(e.sla_pct,'pct')+'</td><td class="num">'+fmtK(e.ciclo_dias,'dias')+'</td><td class="num">'+moeda(e.saving)+'</td></tr>';}).join(''):'<tr><td colspan="7"><div class="empty">Sem cota&ccedil;&otilde;es no per&iacute;odo.</div></td></tr>';
 var est=d.estrategico||{};
 el('din_sub').innerHTML='Valor em OC no per&iacute;odo, por categoria &middot; top 3 fornecedores = '+String(est.concentracao_top3_pct||0).replace('.',',')+'% do valor';
 el('din_cat').innerHTML=barras((est.spend_por_categoria||[]).slice(0,6),'categoria','valor',moeda);
 el('din_forn').innerHTML=barras(est.top_fornecedores||[],'fornecedor','valor',moeda);
}
function fillSel(id,ops,cur,todos){
 var s=el(id);if(!s)return;var h='<option value="">'+todos+'</option>';
 ops.forEach(function(o){h+='<option value="'+esc(o)+'"'+(o===cur?' selected':'')+'>'+esc(o)+'</option>';});
 if(cur&&ops.indexOf(cur)<0)h+='<option value="'+esc(cur)+'" selected>'+esc(cur)+'</option>';
 s.innerHTML=h;
}
function setFiltro(){FCAT=el('f_cat').value;FCOMP=el('f_comp').value;carregar();}
function mbars(m){
 if(!m.length)return '<div class="empty">Sem dados.</div>';
 var mx=Math.max.apply(null,m.map(function(x){return x.valor_oc||0;}).concat([1]));
 if(mx<=1&&!m.some(function(x){return x.valor_oc>0;}))return '<div class="empty">Nenhuma OC nos &uacute;ltimos 12 meses.</div>';
 return '<div class="mbars" role="img" aria-label="Valor em OC por m&ecirc;s">'+m.map(function(x,i){var h=Math.round((x.valor_oc||0)/mx*100);
  return '<div class="mb'+(i===m.length-1?' cur':'')+'" title="'+mesbr(x.mes)+': '+moeda(x.valor_oc)+' &middot; saving '+moeda(x.saving)+' &middot; '+num(x.ocs)+' OCs"><i style="height:'+h+'%"></i><small>'+mesbr(x.mes).slice(0,3)+'</small></div>';}).join('')+'</div>';
}
function plain(h){var t=document.createElement('div');t.innerHTML=h;return t.textContent;}
function reportHtml(){
 var d=DADOS||{},g=d.gestor||{},est=d.estrategico||{},per=g.periodo||{},L=kpiLinhas();
 var melhor=L.filter(function(x){return x.va.s>0;}).map(function(x){return plain(x.k.t);});
 var pior=L.filter(function(x){return x.va.s<0;}).map(function(x){return plain(x.k.t);});
 var fora=L.filter(function(x){return x.st==='err';}).map(function(x){return plain(x.k.t);});
 var filt=[FCAT?'categoria '+FCAT:'',FCOMP?'comprador '+FCOMP:''].filter(Boolean).join(', ');
 var css='body{font-family:Arial,sans-serif;color:#060E28;margin:28px;font-size:13px}h1{font-size:20px;margin:0}h2{font-size:14px;margin:22px 0 6px;border-bottom:2px solid #0237FF;padding-bottom:3px}.s{color:#4A5565;font-size:12px}table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #dde3ef;padding:5px 7px;text-align:left;font-size:12px}th{background:#EEF2FB}td.n,th.n{text-align:right}.ok{color:#009B3A}.warn{color:#B9770E}.err{color:#D92D20}ul{margin:6px 0;padding-left:18px}';
 var h='<!DOC'+'TYPE ht'+'ml><html lang="pt-BR"><head><meta charset="utf-8"><title>Report de compras</title><style>'+css+'</style></head><body>';
 h+='<h1>Report de compras</h1><div class="s">'+(per.ini?('Per&iacute;odo '+dbr(per.ini)+' a '+dbr(per.fim)+', comparado com '+dbr(per.ant_ini)+' a '+dbr(per.ant_fim)):'Per&iacute;odo: tudo')+(filt?' &middot; Filtro: '+esc(filt):'')+' &middot; Gerado em '+dbr(String(d.gerado_em||''))+' '+esc(String(d.gerado_em||'').slice(11,16))+'</div>';
 h+='<h2>Resumo</h2><ul><li><b>Melhorou:</b> '+(melhor.length?esc(melhor.join(', ')):'nenhum indicador')+'</li><li><b>Piorou:</b> '+(pior.length?esc(pior.join(', ')):'nenhum indicador')+'</li><li><b>Fora da meta:</b> '+(fora.length?esc(fora.join(', ')):'nenhum')+'</li><li><b>Precisa de decis&atilde;o:</b> '+num(g.pendencias_total||0)+' item(ns) parado(s)</li></ul>';
 h+='<h2>Indicadores</h2><table><tr><th>Indicador</th><th class="n">Atual</th><th>Varia&ccedil;&atilde;o</th><th>Meta</th><th>Situa&ccedil;&atilde;o</th></tr>'+L.map(function(x){return '<tr><td>'+x.k.t+'</td><td class="n">'+fmtK(x.v,x.k.f)+'</td><td>'+x.va.h+'</td><td>'+(x.k.meta?'atrasados '+txtMeta(x.m,'num'):txtMeta(x.m,x.k.f))+'</td><td class="'+x.st+'">'+(ST_TXT[x.st]||'&ndash;')+'</td></tr>';}).join('')+'</table>';
 var pd=g.pendencias||[];
 h+='<h2>Precisa de decis&atilde;o ('+num(g.pendencias_total||0)+')</h2>'+(pd.length?'<table><tr><th>Tipo</th><th>C&oacute;digo</th><th>Item</th><th>Respons&aacute;vel</th><th class="n">Dias</th><th class="n">Valor</th></tr>'+pd.slice(0,20).map(function(x){return '<tr><td>'+esc(x.tipo)+'</td><td>'+esc(x.codigo)+'</td><td>'+esc(x.item)+'</td><td>'+esc(x.responsavel)+'</td><td class="n">'+num(x.dias)+'</td><td class="n">'+moeda(x.valor)+'</td></tr>';}).join('')+'</table>':'<div class="s">Nada parado.</div>');
 var eq=g.equipe||[];
 h+='<h2>Equipe</h2>'+(eq.length?'<table><tr><th>Comprador</th><th class="n">Abertas</th><th class="n">Atrasadas</th><th class="n">Conclu&iacute;das</th><th class="n">No SLA</th><th class="n">Ciclo</th><th class="n">Saving</th><th class="n">Valor OC</th></tr>'+eq.map(function(e){return '<tr><td>'+esc(e.comprador)+'</td><td class="n">'+num(e.abertas)+'</td><td class="n">'+num(e.atrasadas)+'</td><td class="n">'+num(e.concluidas)+'</td><td class="n">'+fmtK(e.sla_pct,'pct')+'</td><td class="n">'+fmtK(e.ciclo_dias,'dias')+'</td><td class="n">'+moeda(e.saving)+'</td><td class="n">'+moeda(e.valor_oc)+'</td></tr>';}).join('')+'</table>':'<div class="s">Sem cota&ccedil;&otilde;es no per&iacute;odo.</div>');
 function lista(arr,c){return arr.length?'<table>'+arr.map(function(x){return '<tr><td>'+esc(x[c])+'</td><td class="n">'+moeda(x.valor)+'</td></tr>';}).join('')+'</table>':'<div class="s">Sem OCs no per&iacute;odo.</div>';}
 h+='<h2>Onde vai o dinheiro</h2><div class="s">Top 3 fornecedores = '+String(est.concentracao_top3_pct||0).replace('.',',')+'% do valor em OC</div>'+lista((est.spend_por_categoria||[]).slice(0,8),'categoria')+'<h2>Top 5 fornecedores</h2>'+lista(est.top_fornecedores||[],'fornecedor');
 h+='<p class="s" style="margin-top:24px">'+(g.metas_origem==='config'?'Metas configuradas pelo time.':'Metas padr&atilde;o, ainda a definir com o time.')+' Gerado pelo Nexo &middot; Sala de comando.</p></body></html>';
 return h;
}
function baixarHtml(){
 var nome='report-compras-'+String(DADOS.gerado_em||'').slice(0,10)+'.html';
 try{var bl=new Blob([reportHtml()],{type:'text/'+'ht'+'ml;charset=utf-8'}),a=document.createElement('a');a.href=URL.createObjectURL(bl);a.download=nome;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},500);}catch(e){}
}
/* PDF gerado no navegador (jsPDF + autotable, carregados so ao clicar). Sem a biblioteca, cai no HTML. */
var PDF_LIBS=['https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js','https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js'];
function carregaJs(u){return new Promise(function(ok,err){var s=document.createElement('script');s.src=u;s.onload=ok;s.onerror=err;document.head.appendChild(s);});}
function carregaPdf(){
 if(window.jspdf&&window.jspdf.jsPDF&&window.jspdf.jsPDF.API.autoTable)return Promise.resolve();
 return carregaJs(PDF_LIBS[0]).then(function(){return carregaJs(PDF_LIBS[1]);});
}
function pt(s){
 s=plain(String(s==null?'':s));
 var R=[['\u2265','>='],['\u2264','<='],['\u2192','->'],['\u25B2 ',''],['\u25BC ',''],['\u2013','-'],['\u2014','-'],['\u201C','"'],['\u201D','"'],['\u2026','...'],['\u00A0',' ']];
 R.forEach(function(r){s=s.split(r[0]).join(r[1]);});
 return s.replace(/[^\x00-\xFF]/g,'');
}
function gerarPdf(){
 var d=DADOS||{},g=d.gestor||{},est=d.estrategico||{},per=g.periodo||{},L=kpiLinhas();
 var doc=new window.jspdf.jsPDF({unit:'mm',format:'a4'});
 var W=doc.internal.pageSize.getWidth(),Hp=doc.internal.pageSize.getHeight(),M=14,y=0;
 var ESC=[6,14,40],MUT=[74,85,101],AZ=[2,55,255],COR={ok:[0,155,58],warn:[185,119,14],err:[217,45,32]};
 doc.setFillColor(AZ[0],AZ[1],AZ[2]);doc.rect(0,0,W,4,'F');
 doc.setFont('helvetica','bold');doc.setFontSize(18);doc.setTextColor(ESC[0],ESC[1],ESC[2]);doc.text('Report de compras',M,15);
 doc.setFont('helvetica','normal');doc.setFontSize(8.5);doc.setTextColor(MUT[0],MUT[1],MUT[2]);
 var filt=[FCAT?'categoria '+FCAT:'',FCOMP?'comprador '+FCOMP:''].filter(Boolean).join(', ');
 var _n=new Date(),_z=function(v){return (v<10?'0':'')+v;};
 var ger=_n.getFullYear()+'-'+_z(_n.getMonth()+1)+'-'+_z(_n.getDate())+' '+_z(_n.getHours())+':'+_z(_n.getMinutes());
 var sub=(per.ini?('Per\u00edodo '+dbr(per.ini)+' a '+dbr(per.fim)+', comparado com '+dbr(per.ant_ini)+' a '+dbr(per.ant_fim)):'Per\u00edodo: tudo')+(filt?'  |  Filtro: '+filt:'')+'  |  Gerado em '+dbr(ger)+' '+ger.slice(11,16);
 doc.text(pt(sub),M,21,{maxWidth:W-2*M});
 y=29;
 function novaSe(h){if(y+h>Hp-16){doc.addPage();y=16;}}
 function titulo(t){novaSe(14);doc.setFont('helvetica','bold');doc.setFontSize(11);doc.setTextColor(ESC[0],ESC[1],ESC[2]);doc.text(pt(t),M,y);doc.setDrawColor(AZ[0],AZ[1],AZ[2]);doc.setLineWidth(0.5);doc.line(M,y+1.5,W-M,y+1.5);y+=5;}
 function tabela(head,body,cfg){
  var o={startY:y,head:[head],body:body,margin:{left:M,right:M,bottom:16},theme:'grid',
   styles:{font:'helvetica',fontSize:8,cellPadding:1.4,textColor:ESC,lineColor:[221,227,239],lineWidth:0.2,overflow:'linebreak'},
   headStyles:{fillColor:[238,242,251],textColor:ESC,fontStyle:'bold'}};
  for(var k in (cfg||{}))o[k]=cfg[k];
  doc.autoTable(o);y=doc.lastAutoTable.finalY+7;
 }
 function nomes(arr){return arr.length?arr.join(', '):'nenhum';}
 var melhor=L.filter(function(x){return x.va.s>0;}).map(function(x){return pt(x.k.t);});
 var pior=L.filter(function(x){return x.va.s<0;}).map(function(x){return pt(x.k.t);});
 var fora=L.filter(function(x){return x.st==='err';}).map(function(x){return pt(x.k.t);});
 titulo('Resumo');
 doc.setFont('helvetica','normal');doc.setFontSize(9);doc.setTextColor(ESC[0],ESC[1],ESC[2]);
 [['Melhorou: ',nomes(melhor)],['Piorou: ',nomes(pior)],['Fora da meta: ',nomes(fora)],['Precisa de decis\u00e3o: ',num(g.pendencias_total||0)+' item(ns) parado(s)']].forEach(function(r){
  var ls=doc.splitTextToSize(pt(r[0]+r[1]),W-2*M-4);novaSe(ls.length*4.2+1);
  doc.setFont('helvetica','bold');doc.text('-',M,y);doc.setFont('helvetica','normal');doc.text(ls,M+4,y);y+=ls.length*4.2+1;
 });
 y+=3;
 titulo('Indicadores');
 var sts=L.map(function(x){return x.st;});
 tabela(['Indicador','Atual','Varia\u00e7\u00e3o','Meta','Situa\u00e7\u00e3o'],L.map(function(x){
  return [pt(x.k.t),pt(fmtK(x.v,x.k.f)),pt(x.va.h),pt(x.k.meta?'atrasados '+txtMeta(x.m,'num'):txtMeta(x.m,x.k.f)),pt(ST_TXT[x.st]||'-')];}),
  {columnStyles:{0:{cellWidth:44},1:{halign:'right',cellWidth:28},4:{cellWidth:22}},
   didParseCell:function(c){if(c.section==='body'&&c.column.index===4&&COR[sts[c.row.index]]){c.cell.styles.textColor=COR[sts[c.row.index]];c.cell.styles.fontStyle='bold';}}});
 var pd=(g.pendencias||[]).slice(0,12);
 titulo('Precisa de decis\u00e3o ('+num(g.pendencias_total||0)+')'+((g.pendencias_total||0)>pd.length?' - os '+pd.length+' mais antigos':''));
 if(pd.length)tabela(['Tipo','C\u00f3digo','Item','Respons\u00e1vel','Dias','Valor'],pd.map(function(x){return [pt(x.tipo),pt(x.codigo),pt(x.item),pt(x.responsavel),num(x.dias),pt(moeda(x.valor))];}),{columnStyles:{4:{halign:'right',cellWidth:12},5:{halign:'right',cellWidth:26}}});
 else{doc.setFontSize(9);doc.text('Nada parado.',M,y);y+=8;}
 var eq=g.equipe||[];
 titulo('Equipe');
 if(eq.length)tabela(['Comprador','Abertas','Atrasadas','Conclu\u00eddas','No SLA','Ciclo','Saving','Valor OC'],eq.map(function(e){return [pt(e.comprador),num(e.abertas),num(e.atrasadas),num(e.concluidas),pt(fmtK(e.sla_pct,'pct')),pt(fmtK(e.ciclo_dias,'dias')),pt(moeda(e.saving)),pt(moeda(e.valor_oc))];}),{columnStyles:{1:{halign:'right'},2:{halign:'right'},3:{halign:'right'},4:{halign:'right'},5:{halign:'right'},6:{halign:'right'},7:{halign:'right'}}});
 else{doc.setFontSize(9);doc.text(pt('Sem cota\u00e7\u00f5es no per\u00edodo.'),M,y);y+=8;}
 titulo('Onde vai o dinheiro');
 var cats=(est.spend_por_categoria||[]).slice(0,6),forn=est.top_fornecedores||[],n=Math.max(cats.length,forn.length),lin=[];
 for(var i=0;i<n;i++){var c=cats[i]||{},f=forn[i]||{};lin.push([pt(c.categoria||''),c.categoria!=null?pt(moeda(c.valor)):'',pt(f.fornecedor||''),f.fornecedor!=null?pt(moeda(f.valor)):'']);}
 if(lin.length)tabela(['Categoria','Valor em OC','Top fornecedores','Valor em OC'],lin,{columnStyles:{1:{halign:'right'},3:{halign:'right'}}});
 doc.setFont('helvetica','normal');doc.setFontSize(8.5);doc.setTextColor(MUT[0],MUT[1],MUT[2]);novaSe(6);
 doc.text(pt('Top 3 fornecedores = '+String(est.concentracao_top3_pct||0).replace('.',',')+'% do valor em OC.'),M,y);y+=5;
 var tp=doc.internal.getNumberOfPages();
 for(var p=1;p<=tp;p++){
  doc.setPage(p);doc.setFont('helvetica','normal');doc.setFontSize(7.5);doc.setTextColor(MUT[0],MUT[1],MUT[2]);
  doc.text(pt((g.metas_origem==='config'?'Metas configuradas pelo time.':'Metas padr\u00e3o, ainda a definir com o time.')+'  Nexo - Sala de comando'),M,Hp-8);
  doc.text('P\u00e1gina '+p+' de '+tp,W-M,Hp-8,{align:'right'});
 }
 doc.save('report-compras-'+ger.slice(0,10)+'.pdf');
}
function baixarReport(){
 if(!DADOS||!DADOS.gestor)return;
 var b=el('btnrep'),t0=b?b.innerHTML:'';
 if(b){b.disabled=true;b.innerHTML='Gerando PDF...';}
 function fim(){if(b){b.disabled=false;b.innerHTML=t0;}}
 carregaPdf().then(function(){try{gerarPdf();}catch(e){baixarHtml();}fim();}).catch(function(){baixarHtml();fim();});
}
"""
troca("/* ===== Hist\u00f3ricos (RFQs, RCs, Spend) ===== */", JS + "/* ===== Hist\u00f3ricos (RFQs, RCs, Spend) ===== */")

# ---------- funil centralizado (pedido 01/12): barras centradas, largura proporcional ----------
fi = src.index("function funil(arr){")
ff = src.index("join('')+'</div>';\n}", fi) + len("join('')+'</div>';\n}")
FUNIL = r"""function funil(arr){
 if(!arr||!arr.length)return '<div class="empty">Sem dados.</div>';
 var mx=Math.max.apply(null,arr.map(function(x){return x.qtd||0}).concat([1]));
 return '<div class="funil v2" role="img" aria-label="Funil de compras">'+arr.map(function(x,i){var w=(x.qtd||0)>0?Math.max(6,Math.round((x.qtd||0)/mx*100)):0;
  return '<div class="fstep"><span class="fn">'+esc(x.etapa)+'</span><span class="fbarw"><span class="fbar" style="width:'+w+'%" title="'+esc(x.etapa)+': '+num(x.qtd)+'">'+(w>=12?num(x.qtd):'')+'</span>'+(w<12?'<b class="fout">'+num(x.qtd)+'</b>':'')+'</span><span class="fc" title="em rela&ccedil;&atilde;o &agrave; etapa anterior">'+(i>0?String(x.conv_pct).replace('.',',')+'%':'')+'</span></div>';}).join('')+'</div>';
}"""
src = src[:fi] + FUNIL + src[ff:]
assert src.index("</style>") < src.index("<body")
src = src.replace("</style>", """.funil.v2{gap:6px}
.funil.v2 .fbarw{background:none;display:flex;justify-content:center;align-items:center;gap:6px;min-height:34px}
.funil.v2 .fbar{text-align:center;border-radius:4px;padding:8px 4px;min-width:0;background:linear-gradient(90deg,#0237FF,#4169ff)}
.funil.v2 .fout{font-size:12px;color:var(--escuro)}
</style>""", 1)

# ---------- periodo personalizado (pedido 02/12): De / Ate com calendario ----------
troca('<button type="button" aria-pressed="false" onclick="setPeriodo(0,this)">Tudo</button>\n</div>',
      '<button type="button" aria-pressed="false" onclick="setPeriodo(0,this)">Tudo</button>\n'
      '<button type="button" aria-pressed="false" id="per_btn" onclick="abrePer(event)" aria-haspopup="dialog" aria-expanded="false" title="Escolher as datas">&#128197; <span id="per_lbl">Personalizado</span></button>\n'
      '</div>\n'
      '<div class="perpop" id="perpop" role="dialog" aria-label="Per&iacute;odo personalizado" hidden>'
      '<div class="perrow"><label for="p_de">De<input type="date" id="p_de"></label><label for="p_ate">At&eacute;<input type="date" id="p_ate"></label></div>'
      '<div class="perat"><button type="button" onclick="atalhoPer(7)">7 dias</button><button type="button" onclick="atalhoPer(15)">15 dias</button><button type="button" onclick="atalhoPer(\'mes\')">Este m&ecirc;s</button><button type="button" onclick="atalhoPer(\'mesant\')">M&ecirc;s passado</button></div>'
      '<div class="permsg" id="per_msg"></div>'
      '<div class="perbt"><button type="button" class="btn" onclick="fechaPer()">Cancelar</button><button type="button" class="btn pri" onclick="aplicaPer()">Aplicar</button></div>'
      '</div>')
troca("function setPeriodo(d,btn){PERIODO=d;HIST=null;", "function setPeriodo(d,btn){PERIODO=d;PDE='';PATE='';perLabel();fechaPer();HIST=null;")
troca("dias:PERIODO,categoria:FCAT", "dias:(PDE?0:PERIODO),de:PDE,ate:PATE,categoria:FCAT")
troca("{acao:'Historicos',dias:PERIODO,ctx:ctx()}", "{acao:'Historicos',dias:(PDE?0:PERIODO),de:PDE,ate:PATE,ctx:ctx()}")
src = src.replace("</style>", """.top{position:sticky}
.perpop{position:absolute;right:20px;top:52px;z-index:20;background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:0 10px 30px rgba(6,14,40,.16);padding:14px;width:330px}
.perrow{display:flex;gap:10px}
.perrow label{flex:1;display:flex;flex-direction:column;gap:4px;font-size:11.5px;font-weight:600;color:var(--mut)}
.perrow input{padding:7px 8px;border:1px solid var(--line);border-radius:9px;font:inherit;font-size:13px;color:var(--escuro)}
.perrow input:focus-visible{outline:3px solid var(--vibrante);outline-offset:1px}
.perat{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.perat button{background:var(--cinza);border:0;border-radius:99px;padding:4px 10px;font:inherit;font-size:11.5px;font-weight:600;color:var(--mut);cursor:pointer}
.perat button:hover{color:var(--vibrante)}
.permsg{color:var(--err);font-size:12px;min-height:16px;margin-top:6px}
.perbt{display:flex;justify-content:flex-end;gap:8px;margin-top:4px}
.btn.pri{background:var(--vibrante);color:#fff;border-color:var(--vibrante)}
</style>""", 1)
troca("/* ===== Painel do gestor (IAG-316) ===== */", r"""/* ===== Periodo personalizado (IAG-316) ===== */
var PDE='',PATE='';
function isoD(d){var z=function(v){return (v<10?'0':'')+v;};return d.getFullYear()+'-'+z(d.getMonth()+1)+'-'+z(d.getDate());}
function brD(s){var p=String(s).split('-');return p[2]+'/'+p[1];}
function perLabel(){var l=el('per_lbl');if(l)l.textContent=PDE?(brD(PDE)+' a '+brD(PATE)+'/'+PATE.slice(0,4)):'Personalizado';}
function abrePer(ev){if(ev)ev.stopPropagation();var p=el('perpop');if(!p.hidden){fechaPer();return;}
 var h=new Date(),a=new Date();a.setDate(h.getDate()-6);
 el('p_de').value=PDE||isoD(a);el('p_ate').value=PATE||isoD(h);el('p_de').max=isoD(h);el('p_ate').max=isoD(h);
 el('per_msg').textContent='';p.hidden=false;el('per_btn').setAttribute('aria-expanded','true');el('p_de').focus();}
function fechaPer(){var p=el('perpop');if(p&&!p.hidden){p.hidden=true;el('per_btn').setAttribute('aria-expanded','false');}}
function atalhoPer(k){var h=new Date(),a=new Date(),b=new Date();
 if(k==='mes'){a=new Date(h.getFullYear(),h.getMonth(),1);b=h;}
 else if(k==='mesant'){a=new Date(h.getFullYear(),h.getMonth()-1,1);b=new Date(h.getFullYear(),h.getMonth(),0);}
 else{a.setDate(h.getDate()-(k-1));b=h;}
 el('p_de').value=isoD(a);el('p_ate').value=isoD(b);el('per_msg').textContent='';}
function aplicaPer(){var de=el('p_de').value,ate=el('p_ate').value;
 if(!de||!ate){el('per_msg').textContent='Escolha as duas datas.';return;}
 if(de>ate){el('per_msg').textContent='A data inicial tem que ser antes da final.';return;}
 PDE=de;PATE=ate;PERIODO='p:'+de+':'+ate;HIST=null;
 var bs=document.querySelectorAll('#seg button');for(var i=0;i<bs.length;i++)bs[i].setAttribute('aria-pressed',bs[i].id==='per_btn'?'true':'false');
 perLabel();fechaPer();carregar();}
document.addEventListener('click',function(e){var p=el('perpop');if(p&&!p.hidden&&!p.contains(e.target)&&e.target.id!=='per_btn')fechaPer();});
document.addEventListener('keydown',function(e){if(e.key==='Escape')fechaPer();if(e.key==='Enter'&&el('perpop')&&!el('perpop').hidden&&el('perpop').contains(e.target))aplicaPer();});
/* ===== Painel do gestor (IAG-316) ===== */""")
troca("el('gper').innerHTML=per.ini?('Per&iacute;odo '", "el('gper').innerHTML=per.ini?((per.personalizado==='S'?'Per&iacute;odo escolhido ':'Per&iacute;odo ')")
src = src.replace("Per&iacute;odo escolhido '+dbr(per.ini)", "Per&iacute;odo escolhido '+dbr(per.ini)")

assert "{{" not in src
assert "print" not in src.lower(), "a plataforma devolve em BASE64 paginas com print"
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo"), exist_ok=True)
open(os.path.join(AQUI, "novo", "PARSE_Page_Html.txt"), "w", encoding="utf-8").write(src)
print("PARSE_Page_Html novo:", len(src), "chars")
