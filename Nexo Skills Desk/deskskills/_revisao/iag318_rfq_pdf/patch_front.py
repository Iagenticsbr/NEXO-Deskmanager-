# -*- coding: utf-8 -*-
"""IAG-318: botao "Baixar report (PDF)" no Dossie da RFQ (8531 PARSE_Page_Html).
So acrescenta: 1 botao no cabecalho do Dossie + 1 <script> no fim da pagina. Nada existente muda.
PDF gerado no navegador (jsPDF + autotable, carregados so no clique), com os dados que o Dossie ja carregou
(DOS) + o parecer tecnico (acao ParecerTecnico op=consultar, so leitura).
Regras: sem "print" no codigo (a plataforma passa a servir a pagina em BASE64), sem "{{", texto cp1252.
uso: python patch_front.py -> novo/PARSE_Page_Html.txt"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "live", "8531", "PARSE_Page_Html.txt"), encoding="utf-8").read()
assert "IAG-318" not in src, "patch ja aplicado na base"

BTN_ANCORA = '<button type="button" class="btn ghost mini" id="fs_dossie_btn"'
assert src.count(BTN_ANCORA) == 1
src = src.replace(BTN_ANCORA, '<button type="button" class="btn ghost mini" id="rep_rfq_btn" onclick="baixarReportRFQ()" title="Baixar o report desta cota\u00e7\u00e3o em PDF">Baixar report (PDF)</button>' + BTN_ANCORA)

JS = r"""<script>/* IAG-318: report da cotacao em PDF */
(function(){
var LIBS=['https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js','https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js'];
function js(u){return new Promise(function(ok,er){var s=document.createElement('script');s.src=u;s.onload=ok;s.onerror=er;document.head.appendChild(s);});}
function libs(){if(window.jspdf&&window.jspdf.jsPDF&&window.jspdf.jsPDF.API.autoTable)return Promise.resolve();return js(LIBS[0]).then(function(){return js(LIBS[1]);});}
function t(s){s=String(s==null?'':s);var R=[['\u2265','>='],['\u2264','<='],['\u2192','->'],['\u2013','-'],['\u2014','-'],['\u201C','"'],['\u201D','"'],['\u2018',"'"],['\u2019',"'"],['\u2026','...'],['\u00A0',' '],['\u2022','-']];R.forEach(function(r){s=s.split(r[0]).join(r[1]);});return s.replace(/[^\x00-\xFF]/g,'').replace(/\s+/g,' ').trim();}
function n(v){var x=Number(String(v==null?'':v).replace(',','.'));return isNaN(x)?null:x;}
function brl(v){var x=n(v);if(x===null||String(v).trim()==='')return '-';return 'R$ '+x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});}
function dt(s){var m=String(s||'').match(/(\d{4})-(\d{2})-(\d{2})[ T]?(\d{2}:\d{2})?/);return m?(m[3]+'/'+m[2]+'/'+m[1]+(m[4]?' '+m[4]:'')):(t(s)||'-');}
function v(s){s=t(s);return s&&s!=='0'?s:'-';}
function parecer(rfq){
 var w=(typeof W_CENTRAL!=='undefined')?W_CENTRAL:'';if(!w)return Promise.resolve(null);
 return api(w,{acao:'ParecerTecnico',op:'consultar',chaveRFQ:rfq,ctx:(window.NX_CTX&&window.NX_CTX.ctx)||''}).then(function(r){if(!r||r.ok!=='S')return null;try{return JSON.parse(r.dados_json||'{}');}catch(e){return null;}}).catch(function(){return null;});
}
/* pacote com varios itens: le o dossie de cada linha (PACOTE-01, -02, ...) da rodada atual. So leitura. */
function itens(D){
 var r=(D.rodadas||[]).filter(function(x){return String(x.rodada)===String(D.rodada||1);})[0];
 var k=r?Number(r.itens)||1:1,pac=r&&r.pacote;
 if(k<2||!pac||!/-\d{2}$/.test(String(D.rfq.rfq||'')))return Promise.resolve([D]);
 var cods=[];for(var i=1;i<=Math.min(k,40);i++)cods.push(pac+'-'+(i<10?'0':'')+i);
 return Promise.all(cods.map(function(c){if(c===D.rfq.rfq)return Promise.resolve(D);
   return api(W95,Object.assign({acao:'Dossie',chaveRFQ:c},nxQ())).then(function(x){if(!x||x.ok!=='S')return null;try{return JSON.parse(x.dossie_json);}catch(e){return null;}}).catch(function(){return null;});}))
  .then(function(L){L=L.filter(Boolean);return L.length?L:[D];});
}
function calc(X){var qx=X.rfq||{},qt=n(qx.qtd)||1,e=n(qx.valor),w=(X.propostas||[]).filter(function(p){return String(p.status||'').toLowerCase()==='vencedora';})[0];
 if(!w)return {est:e,venc:null};var pu=n(w.preco)||0,fu=n(w.valor_negociado);if(fu===null||String(w.valor_negociado).trim()==='')fu=pu;return {est:e,venc:w,tot:fu*qt,neg:(pu-fu)*qt};}
function gerar(D,P,LIST){
 LIST=(LIST&&LIST.length)?LIST:[D];var multi=LIST.length>1;
 var q=D.rfq||{},props=(D.propostas||[]).slice(),forn=D.fornecedores||[],rods=D.rodadas||[],tl=[],oc=D.oc,vistos={};
 var rodAtual=rods.filter(function(r){return String(r.rodada)===String(D.rodada||1);})[0];
 LIST.forEach(function(X){(X.timeline||[]).forEach(function(e){var k=[e.data,e.tipo,e.quem,e.detalhe].join('|');if(!vistos[k]){vistos[k]=1;tl.push(e);}});});
 var doc=new window.jspdf.jsPDF({unit:'mm',format:'a4'}),W=doc.internal.pageSize.getWidth(),H=doc.internal.pageSize.getHeight(),M=14,y=0;
 var ESC=[6,14,40],MUT=[74,85,101],AZ=[2,55,255],OK=[0,155,58],ER=[217,45,32],WA=[185,119,14];
 var qtd=n(q.qtd)||1,est=n(q.valor);
 function nova(h){if(y+h>H-16){doc.addPage();y=16;}}
 function tit(s){nova(14);doc.setFont('helvetica','bold');doc.setFontSize(11);doc.setTextColor(ESC[0],ESC[1],ESC[2]);doc.text(t(s),M,y);doc.setDrawColor(AZ[0],AZ[1],AZ[2]);doc.setLineWidth(0.5);doc.line(M,y+1.5,W-M,y+1.5);y+=5;}
 function tab(head,body,cfg){var o={startY:y,head:head?[head.map(t)]:undefined,body:body.map(function(r){return r.map(function(c){return t(c);});}),margin:{left:M,right:M,bottom:16},theme:'grid',
  styles:{font:'helvetica',fontSize:8,cellPadding:1.4,textColor:ESC,lineColor:[221,227,239],lineWidth:0.2,overflow:'linebreak'},headStyles:{fillColor:[238,242,251],textColor:ESC,fontStyle:'bold'}};
  for(var k in (cfg||{}))o[k]=cfg[k];doc.autoTable(o);y=doc.lastAutoTable.finalY+6;}
 function txt(s,cor){var ls=doc.splitTextToSize(t(s),W-2*M);nova(ls.length*4+2);doc.setFont('helvetica','normal');doc.setFontSize(8.5);doc.setTextColor.apply(doc,cor||ESC);doc.text(ls,M,y);y+=ls.length*4+2;}
 // cabecalho
 doc.setFillColor(AZ[0],AZ[1],AZ[2]);doc.rect(0,0,W,4,'F');
 doc.setFont('helvetica','bold');doc.setFontSize(17);doc.setTextColor(ESC[0],ESC[1],ESC[2]);doc.text('Report da cota\u00e7\u00e3o',M,15);
 doc.setFontSize(10.5);doc.text(t(multi&&rodAtual?rodAtual.pacote:(q.rfq||'')),W-M,15,{align:'right'});
 var ag=new Date(),z=function(x){return (x<10?'0':'')+x;};
 doc.setFont('helvetica','normal');doc.setFontSize(8.5);doc.setTextColor(MUT[0],MUT[1],MUT[2]);
 doc.text(t('RC '+v(q.rc)+'  |  Status: '+v(q.status)+'  |  Rodada '+(D.rodada||1)+(rods.length>1?' de '+rods.length:'')+'  |  Gerado em '+z(ag.getDate())+'/'+z(ag.getMonth()+1)+'/'+ag.getFullYear()+' '+z(ag.getHours())+':'+z(ag.getMinutes())),M,21);
 y=28;
 // dados
 tit('Dados da cota\u00e7\u00e3o');
 var estT=LIST.reduce(function(a,X){return a+(n((X.rfq||{}).valor)||0);},0);
 var kv=[multi?['Itens',LIST.length+' itens (ver tabela abaixo)','Pacote',v(rodAtual&&rodAtual.pacote)]:['Item',v(q.item)+(q.codigo_item?' ('+t(q.codigo_item)+')':''),'Quantidade',v(q.qtd)+(q.unidade&&q.unidade!=='0'?' '+t(q.unidade):'')],
  ['Categoria',v(q.categoria),'Centro de custo',v(q.centro_custo)],
  ['Requisitante',v(q.requisitante||q.solicitante),'Urg\u00eancia',v(q.urgencia)],
  ['Gestor (RC)',v(q.aprovador_gestor),'Aprovador de compras',v(q.aprovador_compras)],
  ['Solicitada em',dt(q.data_solicitacao),'Necess\u00e1ria em',dt(q.data_necessidade)],
  ['Valor estimado'+(multi?' (total)':''),brl(multi?estT:q.valor),'Cond. pagamento / prazo',v(q.condicao_pagamento)+' / '+v(q.prazo_entrega)]];
 tab(null,kv,{theme:'plain',styles:{font:'helvetica',fontSize:8.5,cellPadding:1.1,textColor:ESC},columnStyles:{0:{fontStyle:'bold',cellWidth:30,textColor:MUT},1:{cellWidth:61},2:{fontStyle:'bold',cellWidth:38,textColor:MUT}}});
 var jus=t(q.justificativa);if(jus&&jus!=='0')txt('Justificativa: '+jus,MUT);
 // itens do pacote (RFQ com varios itens): cada linha tem o seu dossie
 if(multi){
  var C=LIST.map(calc),ti=0,te=0,ts=0,tn=0,nv=0;
  tit('Itens da cota\u00e7\u00e3o ('+LIST.length+')');
  tab(['#','Item','Qtd','Estimado','Propostas','Vencedora','Valor final','Saving vs. estim.'],LIST.map(function(X,i){var c=C[i],qx=X.rfq||{};
    te+=c.est||0;if(c.venc){nv++;ti+=c.tot;ts+=(c.est||0)-c.tot;tn+=c.neg;}
    return [String(i+1),v(qx.item),v(qx.qtd),brl(qx.valor),String((X.propostas||[]).length),c.venc?v(c.venc.fornecedor):'-',c.venc?brl(c.tot):'-',(c.venc&&c.est)?brl(c.est-c.tot):'-'];}),
   {columnStyles:{0:{cellWidth:7},2:{halign:'right'},3:{halign:'right'},4:{halign:'right'},6:{halign:'right'},7:{halign:'right'}},
    foot:[['','Total','',brl(te),'',nv+' de '+LIST.length+' com vencedora',brl(ti),brl(ts)]],footStyles:{fillColor:[238,242,251],textColor:ESC,fontStyle:'bold'}});
 }
 // resultado e saving
 var venc=props.filter(function(p){return String(p.status||'').toLowerCase()==='vencedora';})[0];
 var precos=props.map(function(p){return n(p.preco);}).filter(function(x){return x!==null&&x>0;});
 var menor=precos.length?Math.min.apply(null,precos):null,maior=precos.length?Math.max.apply(null,precos):null;
 var resp=forn.filter(function(f){return /respondido|homologado/i.test(String(f.status||''));}).length;
 tit(multi?'Resultado e saving (pacote)':'Resultado e saving');
 if(multi){
  var rr=rodAtual||{},CC=LIST.map(calc),T={est:0,tot:0,neg:0,v:0};
  CC.forEach(function(c){T.est+=c.est||0;if(c.venc){T.v++;T.tot+=c.tot;T.neg+=c.neg;}});
  var te2=CC.filter(function(c){return c.venc;}).reduce(function(a,c){return a+(c.est||0);},0);
  tab(null,[['Fornecedores convidados',String(rr.fornecedores||forn.length),'Responderam',String(rr.respondidos!=null?rr.respondidos:resp)],
   ['Propostas recebidas',String(LIST.reduce(function(a,X){return a+(X.propostas||[]).length;},0)),'Itens com vencedora',T.v+' de '+LIST.length],
   ['Valor final (itens com vencedora)',brl(T.tot),'Estimado desses itens',brl(te2)],
   ['Saving na negocia\u00e7\u00e3o',brl(T.neg),'Saving vs. estimado',(te2?brl(te2-T.tot)+' ('+((te2-T.tot)/te2*100).toFixed(1).replace('.',',')+'%)':'-')]],
   {theme:'plain',styles:{font:'helvetica',fontSize:8.5,cellPadding:1.1,textColor:ESC},columnStyles:{0:{fontStyle:'bold',cellWidth:50,textColor:MUT},1:{cellWidth:41},2:{fontStyle:'bold',cellWidth:44,textColor:MUT}}});
 }else{
 var res=[['Fornecedores convidados',String(forn.length),'Responderam',String(resp)],['Propostas recebidas',String(props.length),'Menor / maior pre\u00e7o unit.',(menor!==null?brl(menor)+' / '+brl(maior):'-')]];
 var sav=[];
 if(venc){
  var pu=n(venc.preco)||0,fu=n(venc.valor_negociado);if(fu===null||String(venc.valor_negociado).trim()==='')fu=pu;
  var tot=fu*qtd,neg=(pu-fu)*qtd;
  res.push(['Vencedora',v(venc.fornecedor),'Valor final (unit. / total)',brl(fu)+' / '+brl(tot)]);
  sav.push(['Saving na negocia\u00e7\u00e3o',brl(neg)+(pu>0?' ('+((pu-fu)/pu*100).toFixed(1).replace('.',',')+'%)':''),'Saving vs. estimado',(est?brl(est-tot)+' ('+((est-tot)/est*100).toFixed(1).replace('.',',')+'%)':'-')]);
  if(menor!==null&&maior>menor)sav.push(['Economia vs. maior proposta',brl((maior-fu)*qtd),'Motivo da escolha',v(venc.motivo_aprovacao)]);
 }else{res.push(['Vencedora','ainda n\u00e3o escolhida','','']);}
 tab(null,res.concat(sav),{theme:'plain',styles:{font:'helvetica',fontSize:8.5,cellPadding:1.1,textColor:ESC},columnStyles:{0:{fontStyle:'bold',cellWidth:42,textColor:MUT},1:{cellWidth:49},2:{fontStyle:'bold',cellWidth:44,textColor:MUT}}});
 }
 // propostas (no pacote: todas as linhas, com o numero do item)
 var PR=[];LIST.forEach(function(X,i){(X.propostas||[]).forEach(function(p){PR.push({i:i+1,p:p});});});
 tit('Propostas ('+PR.length+')');
 if(PR.length){
  PR.sort(function(a,b){return a.i-b.i||((n(a.p.valor_negociado)||n(a.p.preco)||1e18)-(n(b.p.valor_negociado)||n(b.p.preco)||1e18));});
  var stp=PR.map(function(x){return String(x.p.status||'').toLowerCase();}),off=multi?1:0;
  var hd=['Fornecedor','Pre\u00e7o unit.','Negociado','Economia','Prazo','Condi\u00e7\u00e3o','Status'];if(multi)hd.unshift('Item');
  tab(hd,PR.map(function(x){var p=x.p,r=[v(p.fornecedor),brl(p.preco),(p.valor_negociado&&String(p.valor_negociado).trim()?brl(p.valor_negociado):'-'),(p.economia_pct?String(p.economia_pct).replace('.',',')+'%':'-'),v(p.prazo),v(p.condicao),v(p.status)];if(multi)r.unshift(String(x.i));return r;}),
   {columnStyles:multi?{0:{cellWidth:10},2:{halign:'right'},3:{halign:'right'},4:{halign:'right'}}:{1:{halign:'right'},2:{halign:'right'},3:{halign:'right'}},
    didParseCell:function(c){if(c.section==='body'&&stp[c.row.index]==='vencedora'){c.cell.styles.fontStyle='bold';if(c.column.index===6+off)c.cell.styles.textColor=OK;}}});
 }else txt('Nenhuma proposta recebida.',MUT);
 // rodadas
 if(rods.length){
  tit('Rodadas de negocia\u00e7\u00e3o ('+rods.length+')');
  tab(['Rodada','Cota\u00e7\u00e3o','In\u00edcio','Convidados','Responderam','Propostas','Melhor pre\u00e7o','Situa\u00e7\u00e3o'],rods.map(function(r){
   return ['Rodada '+r.rodada+(String(r.rodada)===String(D.rodada_vigente)?' (vigente)':''),v(r.rfq),dt(r.data_inicio),String(r.fornecedores||0),String(r.respondidos||0),String(r.propostas||0),(r.melhor_preco?brl(r.melhor_preco):'-'),(r.oc?'OC '+t(r.oc):(r.aprovada?'Aprovada':'Em andamento'))];}),
   {columnStyles:{3:{halign:'right'},4:{halign:'right'},5:{halign:'right'},6:{halign:'right'}}});
 }
 // parecer
 tit('Parecer t\u00e9cnico do requisitante');
 if(!P||!P.existe)txt('N\u00e3o foi solicitado parecer t\u00e9cnico para esta cota\u00e7\u00e3o.',MUT);
 else if(P.status==='pendente')txt('Aguardando parecer de '+(P.requisitante_nome||P.requisitante_email||'')+' (pedido em '+dt(P.solicitado_em)+').',WA);
 else{
  var rt=P.resultado_txt||(P.resultado==='aprovado'?'Aprovado':(P.resultado==='aprovado_ressalvas'?'Aprovado com ressalvas':(P.resultado==='reprovado'?'Reprovado':'')));
  var cor=P.resultado==='aprovado'?OK:(P.resultado==='reprovado'?ER:WA);
  nova(6);doc.setFont('helvetica','bold');doc.setFontSize(9);doc.setTextColor(cor[0],cor[1],cor[2]);doc.text(t(rt||'Devolvido'),M,y);
  doc.setFont('helvetica','normal');doc.setTextColor(MUT[0],MUT[1],MUT[2]);doc.text(t(' por '+(P.requisitante_nome||P.requisitante_email||'')+' em '+dt(P.devolvido_em)),M+doc.getTextWidth(t(rt||'Devolvido'))+1,y);y+=5;
  if(P.geral)txt('Coment\u00e1rio geral: '+P.geral);
  var fk=P.forn||{},lf=Object.keys(fk).map(function(k){return [v(fk[k].fornecedor||k),v(fk[k].comentario)];});
  if(lf.length)tab(['Fornecedor','Coment\u00e1rio'],lf,{columnStyles:{0:{cellWidth:55}}});
 }
 // trilha
 tit('Trilha de aprova\u00e7\u00f5es e eventos');
 var tr=[];
 if(q.aprovador_gestor&&q.aprovador_gestor!=='0')tr.push(['-','Aprova\u00e7\u00e3o da RC (gestor)',v(q.aprovador_gestor),'']);
 tl.sort(function(a,b){return String(a.data).localeCompare(String(b.data));});
 var corte=tl.length>18?tl.length-18:0;
 tl.slice(corte).forEach(function(e){tr.push([dt(e.data),v(e.tipo),v(e.quem),v(e.detalhe).slice(0,160)]);});
 LIST.forEach(function(X,i){var o=X.oc;if(o)tr.push([dt(o.gerada_em),'OC '+v(o.oc)+' gerada'+(multi?' (item '+(i+1)+')':''),'',v(o.status)+' | '+brl(o.valor)+(o.fornecedor?' | '+t(o.fornecedor):'')]);});
 if(tr.length)tab(['Data','Evento','Quem','Detalhe'],tr,{columnStyles:{0:{cellWidth:26},1:{cellWidth:44},2:{cellWidth:38}}});
 else txt('Sem eventos registrados.',MUT);
 if(corte)txt('Mostrando os 18 eventos mais recentes de '+tl.length+'.',MUT);
 var tp=doc.internal.getNumberOfPages();
 for(var p=1;p<=tp;p++){doc.setPage(p);doc.setFont('helvetica','normal');doc.setFontSize(7.5);doc.setTextColor(MUT[0],MUT[1],MUT[2]);doc.text(t('Nexo - '+(q.rfq||'')),M,H-8);doc.text('P\u00e1gina '+p+' de '+tp,W-M,H-8,{align:'right'});}
 doc.save('report-'+t(q.rfq||'cotacao').replace(/[^A-Za-z0-9_-]+/g,'_')+'.pdf');
}
window.baixarReportRFQ=function(){
 if(typeof DOS==='undefined'||!DOS||!DOS.rfq){toast('Abra uma cota\u00e7\u00e3o primeiro.',true);return;}
 var b=el('rep_rfq_btn'),t0=b?b.innerHTML:'';if(b){b.disabled=true;b.innerHTML='Gerando PDF...';}
 function fim(){if(b){b.disabled=false;b.innerHTML=t0;}}
 var D=DOS;
 Promise.all([libs(),parecer(D.rfq.rfq),itens(D)]).then(function(r){try{gerar(D,r[1],r[2]);}catch(e){if(window.console)console.error('IAG-318 PDF',e);toast('N\u00e3o foi poss\u00edvel gerar o PDF.',true);}fim();})
  .catch(function(){toast('N\u00e3o foi poss\u00edvel carregar o gerador de PDF. Verifique a internet e tente de novo.',true);fim();});
};
})();
</script>"""
i = src.rfind("</body>")
assert i > 0
src = src[:i] + JS + "\n" + src[i:]
assert "{{" not in src
assert "print" not in src.lower(), "a plataforma devolve em BASE64 paginas com print"
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo"), exist_ok=True)
open(os.path.join(AQUI, "novo", "PARSE_Page_Html.txt"), "w", encoding="utf-8").write(src)
print("PARSE_Page_Html novo:", len(src), "chars (+%d)" % (len(src) - len(open(os.path.join(AQUI, "live", "8531", "PARSE_Page_Html.txt"), encoding="utf-8").read())))
