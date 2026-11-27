/* ================= MIA v4: motor de chat unico (Home + popup), comandos, agente, blocos e graficos ================= */
IC.x='<path d="M18 6L6 18M6 6l12 12"/>';IC.expand='<path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>';IC.chat='<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>';
var CHCOL=['#0237FF','#6020EE','#009B3A','#E8A317','#D92D20','#0062FF','#8B96A8','#A9DBFF','#8426EA'];
function ea(s){return esc(s).replace(/"/g,'&quot;')}
function fmtv(v,f){v=Number(v)||0;return f==='brl'?'R$ '+v.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}):v.toLocaleString('pt-BR')}
function abrev(v,f){v=Number(v)||0;var a=Math.abs(v),s=a>=1e6?(a/1e6).toFixed(1).replace('.',',')+' mi':a>=1e3?(a/1e3).toFixed(a>=1e4?0:1).replace('.',',')+' mil':String(Math.round(a*10)/10).replace('.',',');return (v<0?'-':'')+(f==='brl'?'R$ ':'')+s}
function cortar(s,n){s=String(s==null?'':s);return s.length>n?s.slice(0,n-1)+'\u2026':s}
/* ---- graficos (SVG/HTML, sem bibliotecas) ---- */
function chartEl(g){var d=document.createElement('div');d.className='chart';var S=g.series||[],L=g.labels||[],f=g.formato,h='<h4>'+esc(g.titulo||'')+'</h4>';
if(!L.length||!S.length){d.innerHTML=h+'<div class="more">Sem dados para este gr\u00e1fico.</div>';return d}
var mx=1;S.forEach(function(s){(s.valores||[]).forEach(function(v){mx=Math.max(mx,Number(v)||0)})});
if(g.tipo==='donut'){var vs=S[0].valores||[],tot=vs.reduce(function(a,b){return a+(Number(b)||0)},0)||1,r=52,c=2*Math.PI*r,off=0,sg='';
vs.forEach(function(v,i){var len=(Number(v)||0)/tot*c;sg+='<circle cx="70" cy="70" r="'+r+'" fill="none" stroke="'+CHCOL[i%CHCOL.length]+'" stroke-width="22" stroke-dasharray="'+len+' '+(c-len)+'" stroke-dashoffset="'+(-off)+'" transform="rotate(-90 70 70)"><title>'+ea(L[i])+': '+fmtv(v,f)+'</title></circle>';off+=len});
h+='<div class="dn"><svg viewBox="0 0 140 140" role="img" aria-label="'+ea(g.titulo)+'"><circle cx="70" cy="70" r="'+r+'" fill="none" stroke="#EEF2FB" stroke-width="22"/>'+sg+'</svg><ul>'+vs.map(function(v,i){return '<li><span class="sw" style="background:'+CHCOL[i%CHCOL.length]+'"></span><span>'+esc(cortar(L[i],26))+' <b>'+fmtv(v,f)+'</b> <span class="muted" style="color:var(--faint)">'+Math.round((Number(v)||0)/tot*100)+'%</span></span></li>'}).join('')+'</ul></div>'}
else if(g.tipo==='line'){var W=360,H=170,pl=46,pb=26,pt=12,pr=10,n=L.length,iw=W-pl-pr,ih=H-pb-pt;
function X(i){return pl+(n<2?iw/2:i*iw/(n-1))}function Y(v){return pt+ih-(Number(v)||0)/mx*ih}
var gr='';for(var k=0;k<=4;k++){var yy=pt+ih-k*ih/4;gr+='<line x1="'+pl+'" x2="'+(W-pr)+'" y1="'+yy+'" y2="'+yy+'" stroke="#EEF2FB"/><text x="'+(pl-6)+'" y="'+(yy+3)+'" text-anchor="end" font-size="9" fill="#8B96A8">'+abrev(mx*k/4,f)+'</text>'}
var ls='',step=Math.ceil(n/6);S.forEach(function(s,si){var pts=(s.valores||[]).map(function(v,i){return X(i)+','+Y(v)}).join(' ');ls+='<polyline points="'+pts+'" fill="none" stroke="'+CHCOL[si%CHCOL.length]+'" stroke-width="2.2" stroke-linejoin="round"/>';(s.valores||[]).forEach(function(v,i){ls+='<circle cx="'+X(i)+'" cy="'+Y(v)+'" r="3.2" fill="'+CHCOL[si%CHCOL.length]+'"><title>'+ea(L[i])+' \u00b7 '+ea(s.nome)+': '+fmtv(v,f)+'</title></circle>'})});
var xl=L.map(function(l,i){return i%step===0?'<text x="'+X(i)+'" y="'+(H-8)+'" text-anchor="middle" font-size="9" fill="#8B96A8">'+esc(cortar(l,8))+'</text>':''}).join('');
h+='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+ea(g.titulo)+'">'+gr+ls+xl+'</svg>'}
else if(g.orient==='h'&&S.length===1){h+=(S[0].valores||[]).map(function(v,i){return '<div class="hb"><span class="l" title="'+ea(L[i])+'">'+esc(L[i])+'</span><span class="t"><i style="width:'+Math.max(2,Math.round((Number(v)||0)/mx*100))+'%;background:'+CHCOL[0]+'"></i></span><span class="v">'+fmtv(v,f)+'</span></div>'}).join('')}
else{var W2=360,H2=180,pl2=46,pb2=26,pt2=12,pr2=8,n2=L.length,iw2=W2-pl2-pr2,ih2=H2-pb2-pt2,gw=iw2/n2,bw=Math.min(28,gw*.78/S.length);
var gr2='';for(var k2=0;k2<=4;k2++){var y2=pt2+ih2-k2*ih2/4;gr2+='<line x1="'+pl2+'" x2="'+(W2-pr2)+'" y1="'+y2+'" y2="'+y2+'" stroke="#EEF2FB"/><text x="'+(pl2-6)+'" y="'+(y2+3)+'" text-anchor="end" font-size="9" fill="#8B96A8">'+abrev(mx*k2/4,f)+'</text>'}
var bs='';S.forEach(function(s,si){(s.valores||[]).forEach(function(v,i){var hh=(Number(v)||0)/mx*ih2,x=pl2+i*gw+(gw-bw*S.length)/2+si*bw;bs+='<rect x="'+x+'" y="'+(pt2+ih2-hh)+'" width="'+(bw-2)+'" height="'+Math.max(hh,1)+'" rx="3" fill="'+CHCOL[si%CHCOL.length]+'"><title>'+ea(L[i])+' \u00b7 '+ea(s.nome)+': '+fmtv(v,f)+'</title></rect>'})});
var step2=Math.ceil(n2/7),xl2=L.map(function(l,i){return i%step2===0?'<text x="'+(pl2+i*gw+gw/2)+'" y="'+(H2-8)+'" text-anchor="middle" font-size="9" fill="#8B96A8">'+esc(cortar(l,8))+'</text>':''}).join('');
h+='<svg viewBox="0 0 '+W2+' '+H2+'" role="img" aria-label="'+ea(g.titulo)+'">'+gr2+bs+xl2+'</svg>'}
if(S.length>1)h+='<div class="lg2">'+S.map(function(s,i){return '<span style="--c:'+CHCOL[i%CHCOL.length]+'">'+esc(s.nome)+'</span>'}).join('')+'</div>';
h+='<details><summary>Ver dados</summary><div class="tw2"><table class="tbl"><thead><tr><th>Item</th>'+S.map(function(s){return '<th class="n">'+esc(s.nome)+'</th>'}).join('')+'</tr></thead><tbody>'+L.map(function(l,i){return '<tr><td>'+esc(l)+'</td>'+S.map(function(s){return '<td class="n">'+fmtv((s.valores||[])[i],f)+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table></div></details>';
d.innerHTML=h;return d}
/* ---- blocos ricos ---- */
function chipT(t,tom){return '<span class="chip2 '+(tom||'info')+'">'+esc(t)+'</span>'}
function lnkCmd(txt,c){return '<button type="button" class="lnk2" data-act="cmd" data-c="'+ea(c)+'">'+esc(txt)+'</button>'}
function rowKV(l,v){return (v==null||v==='')?'':'<div class="r"><span>'+esc(l)+'</span><b>'+v+'</b></div>'}
function tabela(cols,rows,max){var h='<div class="tw2"><table class="tbl"><thead><tr>'+cols.map(function(c){return '<th'+(c.n?' class="n"':'')+'>'+esc(c.t)+'</th>'}).join('')+'</tr></thead><tbody>'+rows.slice(0,max||15).map(function(r){return '<tr>'+cols.map(function(c){return '<td'+(c.n?' class="n"':'')+'>'+c.f(r)+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table></div>';if(rows.length>(max||15))h+='<div class="more">Mostrando '+(max||15)+' de '+rows.length+'.</div>';return h}
function blocoHtml(b){var t=b.t||b.tipo,h='';
if(t==='lista_rc'){var it=b.itens||[];h=tabela([{t:'RC',f:function(r){return lnkCmd(r.rc,'/rc '+r.rc)}},{t:'Item',f:function(r){return esc(cortar(r.item,34))}},{t:'Solicitante',f:function(r){return esc(cortar(r.solicitante,18))}},{t:'Valor',n:1,f:function(r){return esc(r.valor_fmt)}},{t:'Situa\u00e7\u00e3o',f:function(r){return chipT(cortar(r.etapa,30),r.tom)}}],it,12);if((b.total||0)>Math.min(it.length,12))h+='<div class="more">Total no seu escopo: '+b.total+'. Refine com <b>/rc</b> <i>texto</i>.</div>'}
else if(t==='lista_oc'){h=tabela([{t:'OC',f:function(r){return esc(r.oc)}},{t:'Item',f:function(r){return esc(cortar(r.item,30))}},{t:'Fornecedor',f:function(r){return esc(cortar(r.fornecedor,22))}},{t:'Data',f:function(r){return esc(r.data)}},{t:'Valor',n:1,f:function(r){return esc(r.valor_fmt)}}],b.itens||[],12)}
else if(t==='lista_rfq'){h=tabela([{t:'Cota\u00e7\u00e3o',f:function(r){return '<button type="button" class="lnk2" data-act="rfq" data-rfq="'+ea(r.rfq)+'">'+esc(r.rfq)+'</button>'}},{t:'Item',f:function(r){return esc(cortar(r.item,32))}},{t:'RC',f:function(r){return lnkCmd(r.rc,'/rfq '+r.rc)}},{t:'Status',f:function(r){return esc(cortar(r.status,24))}}],b.itens||[],15)+'<div class="more">Toque no c\u00f3digo da cota\u00e7\u00e3o para abrir, ou na RC para ver o status.</div>'}
else if(t==='status_rc'){h='<div class="stc"><div class="h"><span>'+esc(b.rc)+'</span>'+chipT(b.etapa,b.tom)+'</div>'+rowKV('Solicitante',esc(b.solicitante))+rowKV('Aberta em',esc(b.data_fmt)+(b.dias!=null?' ('+b.dias+' dia(s))':''))+rowKV('Categoria',esc(b.categoria))+rowKV('Centro de custo',esc(b.centro_custo))+rowKV('Urg\u00eancia / necessidade',esc((b.urgencia||'-')+' \u00b7 '+(b.necessidade||'-')))+rowKV('Aprovador',esc(b.aprovador))+rowKV('Total',esc(b.total_fmt))+
'<h5>Itens</h5>'+tabela([{t:'Item',f:function(r){return esc(cortar(r.item,38))}},{t:'Qtd',n:1,f:function(r){return esc(r.qtd+' '+(r.un||''))}},{t:'Valor',n:1,f:function(r){return esc(r.valor_fmt)}}],b.itens||[],10);
if((b.rfqs||[]).length){h+='<h5>Cota\u00e7\u00e3o</h5>'+b.rfqs.map(function(q){return '<div class="r"><span>'+esc(q.rfq)+'</span><b>'+esc(q.status)+' \u00b7 '+q.respondidos+'/'+q.convites+' resp.'+((q.ocs||[]).length?' \u00b7 OC '+esc(q.ocs[0].oc):'')+'</b></div>'}).join('')}
if((b.trilha||[]).length)h+='<h5>Linha do tempo</h5><ul>'+b.trilha.map(function(x){return '<li>'+esc(x.quando)+' \u00b7 '+esc(x.evento)+(x.por?' ('+esc(x.por)+')':'')+'</li>'}).join('')+'</ul>';
h+='<div class="acts">'+((b.rfqs||[]).length?'<button type="button" class="chipx" data-act="cmd" data-c="/rfq '+ea(b.rc)+'">Ver status da cota\u00e7\u00e3o</button>':'')+'<button type="button" class="chipx" data-act="tela" data-t="minhas">Abrir Minhas requisi\u00e7\u00f5es</button></div></div>'}
else if(t==='status_rfq'){h=(b.itens||[]).map(function(q){return '<div class="stc"><div class="h"><span>'+esc(q.rfq)+'</span>'+chipT(q.situacao,/OC|aprovada/i.test(q.situacao)?'ok':'info')+'</div>'+rowKV('RC',lnkCmd(q.rc,'/rc '+q.rc))+rowKV('Item',esc(q.item))+rowKV('Categoria',esc(q.categoria))+rowKV('Criada em',esc(q.criada)+' ('+q.dias+' dia(s))')+rowKV('Convites',q.respondidos+' de '+q.convites+' responderam')+rowKV('Sele\u00e7\u00e3o',esc(q.selecao))+
((q.propostas||[]).length?'<h5>Propostas</h5>'+tabela([{t:'Fornecedor',f:function(r){return esc(cortar(r.fornecedor,22))}},{t:'Pre\u00e7o',n:1,f:function(r){return esc(r.preco_fmt)}},{t:'Prazo',f:function(r){return esc(r.prazo||'-')}},{t:'Status',f:function(r){return esc(r.status)}}],q.propostas,8):'')+
((q.ocs||[]).length?'<h5>Ordens de compra</h5>'+tabela([{t:'OC',f:function(r){return esc(r.oc)}},{t:'Fornecedor',f:function(r){return esc(cortar(r.fornecedor,22))}},{t:'Status',f:function(r){return esc(cortar(r.status,24))}},{t:'Valor',n:1,f:function(r){return esc(r.valor_fmt)}}],q.ocs,6):'')+
'<div class="acts"><button type="button" class="chipx" data-act="rfq" data-rfq="'+ea(q.rfq)+'">Abrir cota\u00e7\u00e3o</button></div></div>'}).join('')}
else if(t==='spend'){h='<div class="kpr">'+(b.kpis||[]).map(function(k){return '<div class="kpi"><b>'+esc(k.v)+'</b><span>'+esc(k.l)+'</span></div>'}).join('')+'</div>'}
else if(t==='abrir_rc'||t==='preencher_rc'){var c=b.campos||{},ls=[];['item','quantidade','unidade','valor_estimado','urgencia','data_necessidade','centro_custo','justificativa'].forEach(function(k){if(c[k])ls.push('<li>'+esc(k.replace('_',' '))+': <b>'+esc(c[k])+'</b></li>')});(c.itens||[]).forEach(function(i){ls.push('<li>item: <b>'+esc(i.item)+'</b>'+(i.quantidade?' \u00d7 '+esc(i.quantidade):'')+'</li>')});
h='<div class="prep"><b>'+(t==='abrir_rc'?'Formul\u00e1rio de RC preparado':'Ajustes no formul\u00e1rio')+'</b>'+(ls.length?'<ul>'+ls.join('')+'</ul>':'<div class="more">Formul\u00e1rio em branco aberto.</div>')+'<div class="more">Nada foi enviado: revise e clique em <b>Abrir chamado</b>.</div><div class="acts" style="margin-top:6px"><button type="button" class="chipx" data-act="tela" data-t="rc">Ir para o formul\u00e1rio</button></div></div>'}
else if(t==='abrir_tela'){h='<div class="acts"><button type="button" class="chipx" data-act="tela" data-t="'+ea(b.tela)+'">Abrir '+esc(b.rotulo||b.tela)+'</button></div>'}
return h}
function aprovarEl(m,bub){var w=document.createElement('div');w.style.marginTop='8px';var hh='';(m.itens||[]).forEach(function(i){hh+='<div class="rowx"><span>'+esc(i.item)+' \u00d7'+esc(i.qtd)+'</span><b>'+esc(i.valor_fmt)+'</b></div>'});
w.innerHTML='<div class="card"><div class="rowx"><span class="muted">Solicitante</span><b>'+esc(m.solicitante)+'</b></div><div class="rowx"><span class="muted">Centro de custo</span><b>'+esc(m.centro_custo||'\u2014')+'</b></div>'+hh+'<div class="rowx"><span class="muted">Total</span><b>'+esc(m.total_fmt)+'</b></div></div>';
var ba=document.createElement('button');ba.type='button';ba.className='pri';ba.textContent='Aprovar';ba.style.marginRight='8px';
var br=document.createElement('button');br.type='button';br.className='chipx';br.textContent='Reprovar';
var bo=document.createElement('button');bo.type='button';bo.className='chipx';bo.textContent='Abrir tela';bo.style.marginLeft='8px';
ba.addEventListener('click',function(){decidirRC(m,'aprovar','',bub,w)});
br.addEventListener('click',function(){var box=document.createElement('div');box.style.marginTop='8px';var inp=document.createElement('input');inp.className='cf';inp.style.cssText='padding:8px 12px;width:100%;box-shadow:none';inp.placeholder='Motivo da reprova\u00e7\u00e3o';inp.setAttribute('aria-label','Motivo da reprova\u00e7\u00e3o');box.appendChild(inp);w.appendChild(box);inp.focus();br.textContent='Confirmar reprova\u00e7\u00e3o';br.onclick=function(){var mo=(inp.value||'').trim();if(!mo){inp.focus();return}decidirRC(m,'reprovar',mo,bub,w)}});
bo.addEventListener('click',function(){ir('apr')});
w.appendChild(ba);w.appendChild(br);w.appendChild(bo);return w}
function decidirRC(m,decisao,motivo,bub,w){var url=NX.frames.mia;if(!url){return}var acao=decisao==='aprovar'?'AprovarRCIndicada':'ReprovarRCIndicada';
var p={acao:acao,rc_pacote:m.pacote};if(decisao==='reprovar')p.motivo=motivo;
w.querySelectorAll('button').forEach(function(x){x.disabled=true});
post(url,p).then(function(d){var msg=document.createElement('p');msg.style.marginTop='8px';if(d&&d.ok==='S'){msg.innerHTML='<b class="chip2 '+(decisao==='aprovar'?'ok':'err')+'">'+(decisao==='aprovar'?'RC aprovada':'RC reprovada')+'</b>';homePerfil()}else{msg.textContent='N\u00e3o foi poss\u00edvel concluir: '+((d&&d.erro)||'erro');w.querySelectorAll('button').forEach(function(x){x.disabled=false})}bub.appendChild(msg)}).catch(function(){var msg=document.createElement('p');msg.textContent='Falha de conex\u00e3o.';bub.appendChild(msg);w.querySelectorAll('button').forEach(function(x){x.disabled=false})})}
/* ---- mensagens (renderizadas em todas as superficies: Home e popup) ---- */
var CONV=[],SURF=[],BUSY=false,HIST=[],C1=null,C2=null;
function renderBub(bub,m){bub.innerHTML='';if(m.pend){bub.innerHTML='<span class="dots" aria-label="MIA est\u00e1 pensando"><i></i><i></i><i></i></span>';return}
if(m.r==='u'){bub.textContent=m.t;return}
if(m.t)bub.innerHTML=md(m.t);
(m.blocos||[]).forEach(function(b){var t=b.t||b.tipo;if(t==='grafico'||t==='spend'){if(t==='spend'){var d=document.createElement('div');d.innerHTML=blocoHtml(b);bub.appendChild(d)}(b.graficos||(b.grafico?[b.grafico]:[])).forEach(function(g){bub.appendChild(chartEl(g))});return}
if(t==='aprovar'){bub.appendChild(aprovarEl(b,bub));return}
var h=blocoHtml(b);if(h){var d2=document.createElement('div');d2.innerHTML=h;bub.appendChild(d2)}})}
function msgDom(m,s){var d=document.createElement('div');d.className='msg '+(m.r==='u'?'u':'m');d.innerHTML=(m.r==='u'?'':'<span class="ava">'+svg('spark',16)+'</span>')+'<div class="bub"></div>';s.chat.appendChild(d);var bub=d.querySelector('.bub');renderBub(bub,m);return bub}
function rolar(s){var e=s.scroll;if(e)e.scrollTop=e.scrollHeight}
function addMsg(m){m.dom=[];SURF.forEach(function(s,i){m.dom[i]=msgDom(m,s);rolar(s)});CONV.push(m);return m}
function updMsg(m){m.pend=false;m.dom.forEach(function(b){renderBub(b,m)});SURF.forEach(rolar)}
function salvarConv(){try{sessionStorage.setItem('nx_mia_h',JSON.stringify(HIST.slice(-12)))}catch(e){}}
function setBusy(b){BUSY=b;['sd','mpsd'].forEach(function(i){var e=document.getElementById(i);if(e)e.disabled=b})}
function chips(l){['chs','mpchs'].forEach(function(id){var b=document.getElementById(id);if(!b)return;b.innerHTML=(l||[]).map(function(s){return '<button type="button" class="chipx" data-act="ask" data-s="'+ea(s)+'">'+esc(s)+'</button>'}).join('')})}
function sugTela(){if(cur==='rc')return ['Preencha a requisi\u00e7\u00e3o para mim','Qual a urg\u00eancia ideal?','Mostre minhas RCs'];return SUG0}
/* ---- ponte com o formulario de RC ---- */
var RC_READY=false,RC_PEND=null,RC_STATE=null;
window.addEventListener('message',function(e){var d=e.data||{};if(d.nx==='rc-ready'){RC_READY=true;if(RC_PEND){var p=RC_PEND;RC_PEND=null;rcPrefill(p)}}else if(d.nx==='rc-state'){RC_STATE=d.state||null}});
function rcPrefill(p){try{document.getElementById('v_rc').contentWindow.postMessage({nx:'prefill',campos:p.campos||{},merge:!!p.merge},'*')}catch(e){}}
function abrirRC(p){if(typeof p==='string')p={texto:p};p=p||{};ir('rc');if(mobile()&&POP.open)popFechar();if(!(p.campos&&Object.keys(p.campos).length))return;if(RC_READY)rcPrefill(p);else RC_PEND=p}
function abrirRFQdossie(rfq){ir('rfq');var tries=0;(function go(){tries++;try{var fr=document.getElementById('v_rfq');if(fr&&fr.contentWindow){fr.contentWindow.postMessage({nx:'open-rfq',rfq:rfq},'*')}}catch(e){}if(tries<8)setTimeout(go,600)})()}
function efeitos(blocos){(blocos||[]).forEach(function(b){var t=b.t||b.tipo;
if(t==='abrir_rc')abrirRC({texto:b.texto_rc,campos:b.campos});
else if(t==='preencher_rc')abrirRC({campos:b.campos,merge:true});
else if(t==='abrir_tela'){var it=achar(b.tela);if(it&&visivel(it))ir(b.tela)}
else if(t==='abrir_rfq'&&b.rfq)abrirRFQdossie(b.rfq)})}
/* ---- envio: comandos de barra e agente ---- */
function telasVisiveis(){var r=[];MENU.forEach(function(g){g.i.forEach(function(it){if(visivel(it))r.push({id:it.id,t:it.t})})});return r}
function falha(m,msg){m.t=msg;m.blocos=[];updMsg(m)}
function enviar(q){q=String(q||'').trim();if(!q||BUSY)return;setBusy(true);addMsg({r:'u',t:q});HIST.push({r:'user',t:q});var m=addMsg({r:'m',pend:true,blocos:[]});
function fim(){setBusy(false);HIST.push({r:'mia',t:(m.t||'').slice(0,400)});salvarConv();var s=SURF[0];var i=document.getElementById(cur==='home'?'mi':'mpi');if(i&&!mobile())i.focus()}
if(q.charAt(0)==='/')comando(q,m,fim);else agente(q,m,fim)}
function comando(q,m,fim){if(!NX.frames.mia){falha(m,'Comandos indispon\u00edveis agora.');fim();return}
post(NX.frames.mia,{acao:'MiaComando',comando:q,op:NX.op}).then(function(d){if(!d||d.ok!=='S')throw new Error((d&&d.erro)||'falha');var r=JSON.parse(d.cmd_json||'{}');
if(r.tipo==='perguntar'){agente(r.texto_pergunta||q,m,fim);return}
if(r.tipo==='abrir_rc'&&!(r.campos&&Object.keys(r.campos).length)){if(r.texto_rc){agente('Quero abrir uma requisi\u00e7\u00e3o de compra: '+r.texto_rc,m,fim);return}abrirRC({});m.t='Abri o formul\u00e1rio de nova requisi\u00e7\u00e3o.';m.blocos=[];updMsg(m);fim();return}
m.t=r.resposta||'';m.blocos=[r];updMsg(m);efeitos([r]);fim()}).catch(function(){falha(m,'N\u00e3o consegui executar o comando agora. Tente de novo em instantes.');fim()})}
function agente(q,m,fim){if(!NX.frames.mia){falha(m,'N\u00e3o consegui consultar a opera\u00e7\u00e3o agora.');fim();return}
var it=achar(cur)||{};
post(NX.frames.mia,{acao:'MiaAgente',pergunta:q,historico:HIST.slice(-9,-1),tela:{id:cur,titulo:it.t||''},form:cur==='rc'?(RC_STATE||{}):{},telas:telasVisiveis(),op:NX.op}).then(function(d){if(!d||d.ok!=='S')throw new Error((d&&d.erro)||'falha');var r=JSON.parse(d.agente_json||'{}');
m.t=r.resposta||'';m.blocos=r.blocos||[];updMsg(m);efeitos(m.blocos);if(r.sugestoes&&r.sugestoes.length)chips(r.sugestoes);fim()}).catch(function(){
/* plano B: MiaHome (respostas por regra) caso o agente nao esteja disponivel */
post(NX.frames.mia,{acao:'MiaHome',pergunta:q,historico:HIST.slice(-6)}).then(function(d){if(!d||d.ok!=='S')throw new Error('falha');var r=JSON.parse(d.mia_json||'{}');m.t=r.resposta||'N\u00e3o encontrei uma resposta para isso.';m.blocos=[];if(r.acao==='abrir_rc'){m.blocos=[{t:'abrir_rc',campos:{}}];updMsg(m);efeitos(m.blocos)}else updMsg(m);fim()}).catch(function(){falha(m,'N\u00e3o consegui consultar agora. Tente de novo em instantes.');fim()})})}
function cmdRun(txt){enviar(txt)}
/* ---- menu de comandos de barra (instancia por campo de texto) ---- */
var COMANDOS=[{c:'/rc',d:'Lista suas RCs. Use /rc c\u00f3digo para ver o status',h:'/rc '},{c:'/rfq',d:'Lista cota\u00e7\u00f5es. Use /rfq c\u00f3digo da RC para ver o status',h:'/rfq '},{c:'/mia spend',d:'Resumo e gr\u00e1ficos de spend. Ex.: /mia spend 30d, mes, ano',h:'/mia spend ',x:0},{c:'/spend',d:'Atalho de /mia spend (aceita per\u00edodo: 30d, 3 meses, mes, ano)',h:'/spend ',x:0},{c:'/mia',d:'Pergunte qualquer coisa \u00e0 MIA',h:'/mia '},{c:'/nova',d:'Abrir uma nova requisi\u00e7\u00e3o com a MIA',h:'/nova '},{c:'/lembrete',d:'Cobrar fornecedor ou aprovador',h:'/lembrete '},{c:'/aprovar',d:'Resumo da RC com bot\u00f5es para aprovar',h:'/aprovar '},{c:'/ajuda',d:'Ver todos os comandos',h:'/ajuda',x:1}];
function cmdBind(inp,menu){var S={open:false,idx:0,lista:[],inp:inp,menu:menu};
inp.addEventListener('input',function(){cmdAtualizar(S)});
inp.addEventListener('keydown',function(e){if(!S.open)return;if(e.key==='ArrowDown'){e.preventDefault();S.idx=(S.idx+1)%S.lista.length;cmdPaint(S)}else if(e.key==='ArrowUp'){e.preventDefault();S.idx=(S.idx-1+S.lista.length)%S.lista.length;cmdPaint(S)}else if(e.key==='Enter'){e.preventDefault();cmdEscolher(S)}else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();cmdFechar(S)}});return S}
function cmdAtualizar(S){var v=S.inp.value||'';if(v.charAt(0)!=='/'){cmdFechar(S);return}var q=v.toLowerCase();S.lista=COMANDOS.filter(function(c){return c.c.indexOf(q)===0||q==='/'});if(!S.lista.length){cmdFechar(S);return}S.open=true;S.idx=0;S.menu.hidden=false;S.inp.setAttribute('aria-expanded','true');cmdPaint(S)}
function cmdPaint(S){S.menu.innerHTML=S.lista.map(function(c,n){return '<button type="button" role="option" class="cmdi" data-n="'+n+'" aria-selected="'+(n===S.idx)+'"><b>'+esc(c.c)+'</b><span>'+esc(c.d)+'</span></button>'}).join('');
Array.prototype.forEach.call(S.menu.querySelectorAll('.cmdi'),function(x){x.addEventListener('mousedown',function(ev){ev.preventDefault();S.idx=Number(x.getAttribute('data-n'));cmdEscolher(S)})})}
function cmdFechar(S){if(!S)return;S.open=false;S.menu.hidden=true;S.inp.setAttribute('aria-expanded','false')}
function cmdEscolher(S){var c=S.lista[S.idx];if(!c)return;if(c.x){cmdFechar(S);S.inp.value='';enviar(c.h)}else{S.inp.value=c.h;cmdFechar(S);S.inp.focus()}}
/* ---- Home ---- */
var SUG0=['Quero abrir uma requisi\u00e7\u00e3o de compra','Gr\u00e1fico do gasto por categoria','Liste minhas RCs em aprova\u00e7\u00e3o'];
function home(){var pn=(NX.nome||'').split(' ')[0]||'';
var v=document.getElementById('v_home');
v.innerHTML='<div class="hs" id="hs"><div class="hw"><div class="hero"><span class="orb">'+svg('spark',26)+'</span><div><h1>Ol\u00e1'+(pn?', '+esc(pn):'')+'. Eu sou a MIA.</h1><p>Sua assistente de IA de compras: gr\u00e1ficos, listas, status de RCs e cota\u00e7\u00f5es, spend e abertura de requisi\u00e7\u00f5es.</p></div></div><div class="kp" id="kp"></div><div class="ins" id="ins"></div><div class="roles" id="roles" role="tablist" aria-label="Minhas vis\u00f5es" hidden></div><div class="cards" id="cards" aria-live="polite"></div><div class="chat" id="chat" role="log" aria-live="polite" aria-label="Conversa com a MIA"></div><div class="chs" id="chs"></div></div></div>'+
'<div class="comp"><form class="cf" id="cf"><div class="cmdm" id="cmdm" role="listbox" aria-label="Comandos" hidden></div><input id="mi" type="text" autocomplete="off" aria-label="Pergunte \u00e0 MIA ou use / para comandos" aria-expanded="false" aria-controls="cmdm" placeholder="Pergunte \u00e0 MIA, pe\u00e7a um gr\u00e1fico ou digite / para comandos\u2026"><button class="send" id="sd" type="submit" aria-label="Enviar">'+svg('send',20)+'</button></form><p class="note">A MIA usa os dados que voc\u00ea tem permiss\u00e3o para ver e n\u00e3o altera nada sozinha. Digite <b>/ajuda</b> para ver os comandos.</p></div>';
C1=cmdBind(document.getElementById('mi'),document.getElementById('cmdm'));
document.getElementById('cf').addEventListener('submit',function(e){e.preventDefault();if(C1.open){cmdEscolher(C1);return}var i=document.getElementById('mi'),q=i.value.trim();if(!q||BUSY)return;i.value='';cmdFechar(C1);enviar(q)});
SURF[0]={chat:document.getElementById('chat'),scroll:document.getElementById('hs')};
CONV.forEach(function(m){m.dom=m.dom||[];m.dom[0]=msgDom(m,SURF[0])});
chips(SUG0);
document.getElementById('ins').innerHTML='<div class="icard"><b>Analisando a opera\u00e7\u00e3o\u2026</b><span>A MIA est\u00e1 lendo seus dados.</span></div>';
boasVindas();homePerfil()}
/* ---- popup persistente ---- */
var POP={open:false,max:false};
function popSalvar(){try{sessionStorage.setItem('nx_mia_pop',JSON.stringify(POP))}catch(e){}}
function popAbrir(){POP.open=true;popSalvar();popVer();var i=document.getElementById('mpi');if(i&&!mobile())setTimeout(function(){i.focus()},50);SURF.forEach(rolar)}
function popFechar(){POP.open=false;popSalvar();popVer();var f=document.getElementById('mfab');if(f&&cur!=='home')f.focus()}
function popVer(){var p=document.getElementById('mpop'),f=document.getElementById('mfab'),emHome=cur==='home';f.hidden=emHome;p.hidden=emHome||!POP.open;p.classList.toggle('max',!!POP.max);f.setAttribute('aria-expanded',String(!p.hidden));f.classList.toggle('on',!p.hidden);f.classList.toggle('up',cur==='rc');f.innerHTML=!p.hidden?svg('x',22):svg('spark',26)}
function popTela(){if(!document.getElementById('mpop'))return;var it=achar(cur);document.getElementById('mptela').textContent=cur==='home'?'Assistente de IA do Nexo':'Voc\u00ea est\u00e1 em: '+((it&&it.t)||cur);popVer();if(cur!=='home')chips(sugTela())}
function popNova(){CONV.forEach(function(m){});CONV=[];HIST=[];salvarConv();SURF.forEach(function(s){s.chat.innerHTML=''});popSaudar();chips(sugTela())}
function popSaudar(){var m={r:'m',t:'Oi! Sou a **MIA**, a IA do Nexo. Posso listar RCs e cota\u00e7\u00f5es, mostrar o status de uma RC, montar **gr\u00e1ficos** de spend, **abrir e preencher** uma requisi\u00e7\u00e3o e te levar para qualquer tela. Eu s\u00f3 leio os dados: nada \u00e9 enviado sem voc\u00ea. Digite **/** para ver os comandos.',blocos:[]};addMsg(m)}
function popInit(){var f=document.getElementById('mfab'),p=document.getElementById('mpop');
document.getElementById('mporb').innerHTML=svg('spark',18);document.getElementById('mpnew').innerHTML=svg('plus',16);document.getElementById('mpmax').innerHTML=svg('expand',16);document.getElementById('mpx').innerHTML=svg('x',16);document.getElementById('mpsd').innerHTML=svg('send',18);
try{var s=JSON.parse(sessionStorage.getItem('nx_mia_pop')||'{}');POP.open=!!s.open;POP.max=!!s.max;HIST=JSON.parse(sessionStorage.getItem('nx_mia_h')||'[]')||[]}catch(e){}
SURF[1]={chat:document.getElementById('mpchat'),scroll:document.getElementById('mpchat')};
if(HIST.length){HIST.forEach(function(h){addMsg({r:h.r==='user'?'u':'m',t:h.t,blocos:[]})})}else popSaudar();
f.addEventListener('click',function(){POP.open?popFechar():popAbrir()});
document.getElementById('mpx').addEventListener('click',popFechar);
document.getElementById('mpmax').addEventListener('click',function(){POP.max=!POP.max;popSalvar();popVer()});
document.getElementById('mpnew').addEventListener('click',popNova);
C2=cmdBind(document.getElementById('mpi'),document.getElementById('mpcmd'));
document.getElementById('mpf').addEventListener('submit',function(e){e.preventDefault();if(C2.open){cmdEscolher(C2);return}var i=document.getElementById('mpi'),q=i.value.trim();if(!q||BUSY)return;i.value='';cmdFechar(C2);enviar(q)});
p.addEventListener('keydown',function(e){if(e.key==='Escape'&&!C2.open)popFechar()});
document.addEventListener('click',function(e){var t=e.target.closest?e.target.closest('[data-act]'):null;if(!t)return;var a=t.getAttribute('data-act');
if(a==='cmd')enviar(t.getAttribute('data-c'));
else if(a==='ask')enviar(t.getAttribute('data-s'));
else if(a==='rfq')abrirRFQdossie(t.getAttribute('data-rfq'));
else if(a==='tela'){var id=t.getAttribute('data-t');if(id==='rc')abrirRC({});else{var it=achar(id);if(it&&visivel(it)){ir(id);if(mobile()&&POP.open)popFechar()}}}});
popTela()}
