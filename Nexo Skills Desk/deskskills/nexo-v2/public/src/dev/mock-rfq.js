/* ==========================================================================
   NEXO v2 — mock-rfq.js  (SÓ DESENVOLVIMENTO)
   Extensão do mock-store para a Central de Cotações (rfq.html):
   - 8451 'Sugerir Fornecedores'  -> {ok:'S', sugestoes_json:'[{nome,tipo,email,motivo,compativel_rc,alerta,chave_cliente}]'}
   - 8451 'Buscar Fornecedor IA'  -> {ok:'S', resultados_json:'[...]', aviso_geral:''}
     (formas lidas de reference/original/rfq.html: sugerir() usa d.sugestoes_json; buscarFornecedorIA() usa d.resultados_json e d.aviso_geral)
   - window.DEVF(f): link "Abrir portal do fornecedor" (jornada atravessa fornecedor.html)
   - estados para verificação por screenshot (query string):
       ?state=erro    Listar falha          ?state=vazio   nenhuma RFQ
       ?state=semrfq  RCs aprovadas sem RFQ ?demo=1        RFQs em todas as etapas (pipeline)
   ========================================================================== */
(function(w){
  'use strict';
  var NXM=w.NXM;if(!NXM)return;
  var qs=new URLSearchParams(w.location.search),st=qs.get('state');
  var iso=function(d){return new Date(Date.now()-d*864e5).toISOString().slice(0,16).replace('T',' ')};
  var fold=function(s){return String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase()};

  /* diretório fictício de fornecedores (o real vem de cadastro de clientes + mercado) */
  var DIR=[
    {nome:'Papelaria Central Ltda',tipo:'cliente',chave_cliente:'5501',email:'comercial@papelariacentral.example',tags:'papelaria escritorio papel material caneta entrega rapida suprimentos',motivo:'Já atende a empresa em materiais de escritório, com entrega em 48 horas.'},
    {nome:'Dell Brasil',tipo:'cliente',chave_cliente:'5502',email:'vendas@dell-empresas.example',tags:'notebook computador monitor tecnologia dell informatica equipamento latitude',motivo:'Fornecedor recorrente de equipamentos, com garantia on-site e bom histórico de entrega.'},
    {nome:'Kabum Empresas',tipo:'mercado',chave_cliente:'',email:'b2b@kabum.example',tags:'notebook monitor periferico tecnologia informatica computador teclado',motivo:'Preço competitivo em periféricos e monitores, faturamento em até 28 dias.'},
    {nome:'Pichau Corporativo',tipo:'mercado',chave_cliente:'',email:'corp@pichau.example',tags:'notebook computador monitor tecnologia informatica hardware',motivo:'Boa disponibilidade de estoque em hardware para volume médio.'},
    {nome:'Flexform Móveis Corporativos',tipo:'mercado',chave_cliente:'',email:'corporativo@flexform.example',tags:'cadeira ergonomica mobiliario movel escritorio ergonomia',motivo:'Linha ergonômica com laudo e prazo de fabricação previsível.'},
    {nome:'Clima Sul Refrigeração',tipo:'mercado',chave_cliente:'',email:'contratos@climasul.example',tags:'manutencao ar condicionado refrigeracao facilities preventiva servico predial',motivo:'Contratos de manutenção preventiva para sedes, com plano de visitas mensais.'},
    {nome:'Frio Norte Serviços',tipo:'mercado',chave_cliente:'',email:'',tags:'manutencao ar condicionado refrigeracao servico predial',motivo:'Atende manutenção predial na região, mas o cadastro não tem e-mail.'},
    {nome:'TransLog Cargas',tipo:'cliente',chave_cliente:'5503',email:'ops@translog.example',tags:'frete transporte logistica carga entrega equipamentos',motivo:'Transportadora com rota SP-RJ diária e seguro de carga incluso.'},
    {nome:'Rápido Sul Logística',tipo:'mercado',chave_cliente:'',email:'comercial@rapidosul.example',tags:'frete transporte logistica carga entrega rapida',motivo:'Prazo curto em entregas urgentes, preço acima da média.'},
    {nome:'Adobe Brasil Revenda Autorizada',tipo:'mercado',chave_cliente:'',email:'licencas@revendaadobe.example',tags:'licenca software adobe creative cloud assinatura criacao design',motivo:'Revenda autorizada com desconto em licenciamento anual por volume.'}
  ];
  function rank(texto){
    var tk=fold(texto).split(/[^a-z0-9]+/).filter(function(x){return x.length>3});
    return DIR.map(function(d){var t=' '+d.tags+' '+fold(d.nome)+' ';var s=tk.filter(function(x){return t.indexOf(x.slice(0,Math.max(4,x.length-2)))>-1}).length;return {d:d,s:s}})
      .filter(function(x){return x.s>0}).sort(function(a,b){return b.s-a.s}).slice(0,4);
  }
  function fmt(r){return r.map(function(x){var d=x.d,o={nome:d.nome,tipo:d.tipo,chave_cliente:d.chave_cliente,email:d.email,motivo:d.motivo,compativel_rc:x.s>=2};if(!o.compativel_rc)o.alerta='Cadastro parcialmente compatível com o item da RC. Confirme antes de convidar.';return o})}

  NXM.on('8451','Sugerir Fornecedores',function(p){
    var r=rank((p.item||'')+' '+(p.categoria||''));
    return {ok:'S',erro:'',sugestoes_json:JSON.stringify(fmt(r))};
  });
  NXM.on('8451','Buscar Fornecedor IA',function(p){
    var r=fmt(rank((p.termos||'')+' '+(p.termos||'')+' '+(p.item||''))),aviso='';
    r=r.filter(function(x,i){return true});
    if(!r.length)aviso='Nenhum fornecedor do cadastro combina com estes termos. Tente palavras mais simples ou convide manualmente.';
    else if(r.some(function(x){return !x.compativel_rc}))aviso='Alguns resultados podem não atender ao item da RC. Confira antes de convidar.';
    return {ok:'S',erro:'',resultados_json:JSON.stringify(r),aviso_geral:aviso};
  });

  /* portal do fornecedor (só DEV): a jornada atravessa fornecedor.html */
  w.DEVF=function(f){
    var r=NXM.db().forn.filter(function(x){return x.chave===f.chave})[0];
    return r?'<a class="nx-btn ghost sm" target="_blank" rel="noopener" href="/dist-dev/fornecedor.html?t='+encodeURIComponent(r.token)+'">Abrir portal do fornecedor</a>':'';
  };

  /* ---------- estados de verificação ---------- */
  var db=NXM.db(),prev=NXM.handlers['8195'];
  if(qs.get('demo')==='1'&&!db.rfqs.some(function(x){return x.rfq==='RFQ-2026-0413'})){
    var R=function(code,item,qtd,val,urg,sol,status,dias){db.rfqs.push({rfq:code,rc:code.replace('RFQ','RC'),item:item,qtd:qtd,valor:val,urgencia:urg,data_necessidade:new Date(Date.now()+15*864e5).toISOString().slice(0,10),aprovador:'Marina Duarte',solicitante:sol,status:status,criada:iso(dias)})};
    var F=function(id,rfq,nome,tipo,email,resp,lemb){db.forn.push({chave:id,rfq:rfq,nome:nome,tipo:tipo,email:email,status:resp?'Respondido':'Convidado',data_convite:iso(6),data_resposta:resp?iso(4):'',lembretes:lemb||0,token:'tok-'+id})};
    var P=function(id,rfq,fid,preco,prazo,cond,status,extra){db.props.push(Object.assign({chave:id,rfq:rfq,chave_fornecedor:fid,preco:preco,prazo:prazo,condicao:cond,obs:'',status:status||'Recebida',anexos:[],data:iso(3)},extra||{}))};
    R('RFQ-2026-0412','Notebook Dell Latitude 5440 16GB','10','48500.00','Alta','Ana Ribeiro','Gerada',1);
    R('RFQ-2026-0413','Licença Adobe Creative Cloud (12 meses)','5','14200.00','Média','Bruno Tavares','Gerada',3);
    F('9101','RFQ-2026-0413','Adobe Brasil Revenda Autorizada','mercado','licencas@revendaadobe.example',true,0);
    F('9102','RFQ-2026-0413','Kabum Empresas','mercado','b2b@kabum.example',false,1);
    P('9201','RFQ-2026-0413','9101','13650.00','5','30 dias',null,{obs:'Desconto de 4% para pagamento antecipado.',anexos:[{nome:'proposta-adobe.pdf',url:'#'}]});
    R('RFQ-2026-0399','Cadeira ergonômica Flexform','20','31000.00','Baixa','Diego Farias','Cotação Aprovada',12);
    F('9103','RFQ-2026-0399','Flexform Móveis Corporativos','mercado','corporativo@flexform.example',true,0);
    P('9202','RFQ-2026-0399','9103','29800.00','25','30 dias','Vencedora',{valor_negociado:'29200.00',economia:'600.00',economia_pct:'2.0',motivo_aprovacao:'Melhor custo total com garantia estendida.'});
    R('RFQ-2026-0395','Manutenção preventiva do ar-condicionado (sede)','1','9800.00','Crítica','Carla Menezes','Cotação Aprovada',20);
    F('9104','RFQ-2026-0395','Clima Sul Refrigeração','mercado','contratos@climasul.example',true,0);
    P('9203','RFQ-2026-0395','9104','9400.00','7','30 dias','Vencedora',{valor_negociado:'9400.00',economia:'0.00',economia_pct:'0.0'});
    db.oc.push({oc:'OC-2026-0399',rfq:'RFQ-2026-0399',status:'OC Gerada',fornecedor:'Flexform Móveis Corporativos',valor:'29200.00',gerada_em:iso(6),enviada_em:'',resposta_erp:'',payload:JSON.stringify({oc:'OC-2026-0399',rfq:'RFQ-2026-0399',fornecedor:'Flexform Móveis Corporativos',valor:'29200.00'},null,1)});
    db.oc.push({oc:'OC-2026-0395',rfq:'RFQ-2026-0395',status:'Enviada ao ERP',fornecedor:'Clima Sul Refrigeração',valor:'9400.00',gerada_em:iso(10),enviada_em:iso(9),resposta_erp:'200 OK',payload:JSON.stringify({oc:'OC-2026-0395',rfq:'RFQ-2026-0395',fornecedor:'Clima Sul Refrigeração',valor:'9400.00'},null,1)});
    [['RFQ-2026-0399','Aprovação','Cotação aprovada: Flexform por R$ 29.200,00.','Marina Duarte'],['RFQ-2026-0399','OC gerada','OC-2026-0399 gerada.','Marina Duarte']].forEach(function(t){db.timeline.push({rfq:t[0],data:iso(6),tipo:t[1],detalhe:t[2],quem:t[3]})});
    db.config.erp_endpoint=db.config.erp_endpoint||'https://erp.exemplo.example/api/ordens';
  }
  if(st==='semrfq'){
    db.rcs.forEach(function(r){if(r.Chave==='101'||r.Chave==='103'){r.Campo33='Aprovado';r.Campo42='Marina Duarte'}});
  }
  if(st==='erro'){NXM.handlers['8195']=function(){return {ok:'N',erro:'O serviço de cotações não respondeu. Tente novamente em instantes.'}}}
  if(st==='vazio'){
    NXM.handlers['8195']=function(p){var r=prev(p);if(p.acao==='Listar'){var j=JSON.parse(r.dados_json);j.rfqs=[];j.rcs_sem_rfq=[];r.dados_json=JSON.stringify(j)}return r};
  }
})(window);
