/* ==========================================================================
   NEXO v2 — mock-store.js  (SÓ DESENVOLVIMENTO; removido do build de produção)
   Simula os webhooks dos Maestros com um banco em localStorage, para que a JORNADA
   funcione de ponta a ponta entre as páginas: RC -> alçada -> RFQ -> fornecedor ->
   proposta -> mapa -> aprovação -> OC -> ERP.
   Roteamento: a URL usada pela página contém __URL_<maestro>__ (ex.: __URL_8162__).
   Contratos idênticos aos Maestros reais (acao/payload/resposta).
   Extensão por página: NXM.on('8451','Sugerir Fornecedores', function(p,db){ return {...} })
   ========================================================================== */
(function(w){
  'use strict';
  var KEY='nx_mock_db_v3';
  var NXM=w.NXM={handlers:{}};
  var now=function(d){var x=d?new Date(Date.now()-d*864e5):new Date();return x.toISOString().slice(0,16).replace('T',' ')};
  var day=function(n){var x=new Date(Date.now()+n*864e5);return x.toISOString().slice(0,10)};

  function seed(){
    var an=function(cat,nivel,rec,extra){return JSON.stringify(Object.assign({requisicao_valida:true,categoria:cat,subcategoria:'',urgencia_avaliada:'media',comprador_sugerido:'Marina Duarte',fornecedores_sugeridos:['Dell Brasil','Kabum Empresas'],perguntas_pendentes:[],resumo_para_comprador:'Requisição consistente com o histórico de compras da área.',dentro_alcada:true,nivel_aprovacao_necessario:nivel,recomendacao:rec||'aprovar',justificativa:'Valor dentro da alçada do aprovador indicado e categoria elegível.',cadeia_escalonamento:['Comprador','Gerente de TI','Diretoria'],condicoes_sugeridas:['Exigir garantia mínima de 12 meses'],riscos:[]},extra||{}))};
    return {
      seq:1000,
      rcs:[
        {Chave:'101',Campo26:'RC-2026-0412',Campo27:'Notebook Dell Latitude 5440 16GB',Campo28:'10',Campo29:'Alta',Campo30:'48500.00',Campo31:'TI - Infraestrutura',Campo32:'Ana Ribeiro',Campo33:'Aberto',Campo54:an('TI e Tecnologia','Gerente de TI','aprovar_com_ressalvas',{dentro_alcada:false,justificativa:'Valor acima da alçada do comprador; requer aprovação de Gerente de TI.',riscos:['Prazo de entrega do fabricante pode exceder 15 dias']}),Campo55:now(0),Campo51:'ana.ribeiro@iagentics.com.br'},
        {Chave:'102',Campo26:'RC-2026-0413',Campo27:'Licença Adobe Creative Cloud (12 meses)',Campo28:'5',Campo29:'Média',Campo30:'14200.00',Campo31:'Marketing',Campo32:'Bruno Tavares',Campo33:'Aguardando aprovação',Campo54:an('TI e Tecnologia','Coordenador de Marketing','aprovar'),Campo55:now(0),Campo51:'bruno.tavares@iagentics.com.br'},
        {Chave:'103',Campo26:'RC-2026-0414',Campo27:'Manutenção preventiva do ar-condicionado (sede)',Campo28:'1',Campo29:'Crítica',Campo30:'9800.00',Campo31:'Facilities',Campo32:'Carla Menezes',Campo33:'Aberto',Campo54:an('Facilities e Infraestrutura','Gerente de Facilities','aprovar'),Campo55:now(0),Campo51:'carla.menezes@iagentics.com.br'},
        {Chave:'104',Campo26:'RC-2026-0415',Campo27:'Cadeira ergonômica Flexform',Campo28:'20',Campo29:'Baixa',Campo30:'31000.00',Campo31:'RH',Campo32:'Diego Farias',Campo33:'Aberto',Campo54:'',Campo55:'',Campo51:'diego.farias@iagentics.com.br'},
        {Chave:'105',Campo26:'RC-2026-0408',Campo27:'Monitor Dell 27" UltraSharp',Campo28:'12',Campo29:'Média',Campo30:'27600.00',Campo31:'TI - Infraestrutura',Campo32:'Ana Ribeiro',Campo33:'Aprovado',Campo54:an('TI e Tecnologia','Gerente de TI','aprovar'),Campo55:now(5),Campo42:'Marina Duarte',Campo50:'Marina Duarte'},
        {Chave:'106',Campo26:'RC-2026-0401',Campo27:'Serviço de transporte de equipamentos (SP-RJ)',Campo28:'1',Campo29:'Média',Campo30:'6400.00',Campo31:'Operações',Campo32:'Eduardo Prado',Campo33:'Aprovado',Campo54:an('Operacoes e Logistica','Coordenador de Operações','aprovar'),Campo55:now(9),Campo42:'Marina Duarte',Campo50:'Marina Duarte'}
      ],
      rfqs:[
        {rfq:'RFQ-2026-0408',rc:'RC-2026-0408',item:'Monitor Dell 27" UltraSharp',qtd:'12',valor:'27600.00',urgencia:'Média',data_necessidade:day(20),aprovador:'Marina Duarte',solicitante:'Ana Ribeiro',status:'Gerada',criada:now(5)},
        {rfq:'RFQ-2026-0401',rc:'RC-2026-0401',item:'Serviço de transporte de equipamentos (SP-RJ)',qtd:'1',valor:'6400.00',urgencia:'Média',data_necessidade:day(12),aprovador:'Marina Duarte',solicitante:'Eduardo Prado',status:'Cotação Aprovada',criada:now(9)}
      ],
      forn:[
        {chave:'201',rfq:'RFQ-2026-0408',nome:'Dell Brasil',tipo:'mercado',email:'vendas@dell-empresas.example',status:'Respondido',data_convite:now(4),data_resposta:now(3),lembretes:0,token:'tok-dell'},
        {chave:'202',rfq:'RFQ-2026-0408',nome:'Kabum Empresas',tipo:'mercado',email:'b2b@kabum.example',status:'Respondido',data_convite:now(4),data_resposta:now(2),lembretes:1,token:'tok-kabum'},
        {chave:'203',rfq:'RFQ-2026-0408',nome:'Pichau Corporativo',tipo:'mercado',email:'corp@pichau.example',status:'Convidado',data_convite:now(4),data_resposta:'',lembretes:1,token:'tok-pichau'},
        {chave:'204',rfq:'RFQ-2026-0401',nome:'TransLog Cargas',tipo:'cliente',email:'ops@translog.example',status:'Respondido',data_convite:now(8),data_resposta:now(7),lembretes:0,token:'tok-translog'},
        {chave:'205',rfq:'RFQ-2026-0401',nome:'Rápido Sul Logística',tipo:'mercado',email:'comercial@rapidosul.example',status:'Respondido',data_convite:now(8),data_resposta:now(6),lembretes:0,token:'tok-rapido'}
      ],
      props:[
        {chave:'301',rfq:'RFQ-2026-0408',chave_fornecedor:'201',preco:'27100.00',prazo:'14',condicao:'30 dias após entrega',obs:'Garantia on-site de 36 meses.',status:'Recebida',anexos:[{nome:'cotacao-dell-0408.pdf',url:'#'}],data:now(3)},
        {chave:'302',rfq:'RFQ-2026-0408',chave_fornecedor:'202',preco:'25890.00',prazo:'21',condicao:'28 dias',obs:'Entrega parcelada em 2 lotes.',status:'Recebida',anexos:[],data:now(2)},
        {chave:'303',rfq:'RFQ-2026-0401',chave_fornecedor:'204',preco:'6100.00',prazo:'3',condicao:'30 dias',obs:'',status:'Vencedora',anexos:[],data:now(7),valor_negociado:'5900.00',economia:'500.00',economia_pct:'7.8',motivo_aprovacao:'Melhor prazo com preço competitivo após negociação.'},
        {chave:'304',rfq:'RFQ-2026-0401',chave_fornecedor:'205',preco:'6650.00',prazo:'5',condicao:'45 dias',obs:'',status:'Nao selecionada',anexos:[],data:now(6)}
      ],
      oc:[],
      timeline:[
        {rfq:'RFQ-2026-0408',data:now(5),tipo:'RFQ gerada',detalhe:'RFQ criada a partir da RC-2026-0408.',quem:'Sistema'},
        {rfq:'RFQ-2026-0408',data:now(4),tipo:'Convite',detalhe:'Convite enviado para Dell Brasil, Kabum Empresas e Pichau Corporativo.',quem:'Marina Duarte'},
        {rfq:'RFQ-2026-0408',data:now(3),tipo:'Resposta',detalhe:'Proposta recebida de Dell Brasil.',quem:'Dell Brasil'},
        {rfq:'RFQ-2026-0408',data:now(2),tipo:'Lembrete',detalhe:'Lembrete enviado a Pichau Corporativo.',quem:'Sistema'},
        {rfq:'RFQ-2026-0408',data:now(2),tipo:'Resposta',detalhe:'Proposta recebida de Kabum Empresas.',quem:'Kabum Empresas'},
        {rfq:'RFQ-2026-0401',data:now(9),tipo:'RFQ gerada',detalhe:'RFQ criada a partir da RC-2026-0401.',quem:'Sistema'},
        {rfq:'RFQ-2026-0401',data:now(7),tipo:'Aprovação',detalhe:'Cotação aprovada: TransLog Cargas por R$ 5.900,00 (economia R$ 500,00).',quem:'Marina Duarte'}
      ],
      templates:[
        {chave:'1',nome:'Convite padrão',categoria:'Convite',assunto:'Solicitação de cotação {rfq}',corpo:'<p>Olá, {fornecedor}. Estamos cotando {item} (qtd {qtd}). Responda até {prazo}.</p>',ativo:'S'},
        {chave:'2',nome:'Pedido de melhor preço',categoria:'Negociação',assunto:'Re: Cotação {rfq}',corpo:'<p>Olá, {fornecedor}. Recebemos sua proposta. Existe margem para melhorar o valor?</p>',ativo:'S'}
      ],
      config:{email_envio:'compras@iagentics.com.br',prazo_resposta:7,min_cotacoes:2,peso_preco:50,peso_prazo:30,peso_condicoes:20,fup_intervalo:2,fup_max:3,erp_endpoint:'',erp_auth:'',instrucoes_mapa:'',prazo_max_entrega:'20',prazos_pagamento_aceitos:'30,60',regras_aceite:''},
      catalogo:[
        {codigo:'NB-5440',descricao:'Notebook Dell Latitude 5440 16GB/512GB',categoria:'TI e Tecnologia',unidade:'UN',preco_referencia:'4850.00'},
        {codigo:'MN-U2723',descricao:'Monitor Dell UltraSharp U2723QE 27"',categoria:'TI e Tecnologia',unidade:'UN',preco_referencia:'2300.00'},
        {codigo:'CD-FLEX',descricao:'Cadeira ergonômica Flexform Presidente',categoria:'Administrativo e Escritorio',unidade:'UN',preco_referencia:'1550.00'},
        {codigo:'LIC-ADOBE',descricao:'Licença Adobe Creative Cloud (12 meses)',categoria:'TI e Tecnologia',unidade:'Licença',preco_referencia:'2840.00'},
        {codigo:'SRV-MANUT',descricao:'Manutenção preventiva de ar-condicionado',categoria:'Facilities e Infraestrutura',unidade:'Serviço',preco_referencia:'9800.00'}
      ],
      fornecedoresCadastrados:{'12345678000190':'Dell Brasil Ltda','98765432000110':'Kabum Comércio Eletrônico S.A.'}
    };
  }

  function load(){try{var s=w.localStorage.getItem(KEY);if(s)return JSON.parse(s)}catch(e){}return null}
  var db=load()||seed();
  function save(){try{w.localStorage.setItem(KEY,JSON.stringify(db))}catch(e){}}
  NXM.reset=function(){db=seed();save();return db};
  NXM.db=function(){return db};
  NXM.state=function(){return {rcs:db.rcs.length,rfqs:db.rfqs.length,forn:db.forn.length,props:db.props.length,oc:db.oc.length}};
  var nid=function(){db.seq+=1;return String(db.seq)};
  var rfqOf=function(c){return db.rfqs.find(function(x){return x.rfq===c})};
  var log=function(rfq,tipo,detalhe,quem){db.timeline.push({rfq:rfq,data:now(0),tipo:tipo,detalhe:detalhe,quem:quem||'Sistema'})};
  var ok=function(o){return Object.assign({ok:'S',erro:''},o||{})};
  var bad=function(m,o){return Object.assign({ok:'N',erro:m},o||{})};

  /* corpo que o 8162 interpola na página de Alçada (HTTP_Lista_Registros.RESPONSE_BODY) */
  NXM.rcListBody=function(){return {root:db.rcs,total:String(db.rcs.length)}};
  w.NX_DB=NXM;

  function fornView(f){return {chave:f.chave,nome:f.nome,tipo:f.tipo,email:f.email,status:f.status,data_convite:f.data_convite,data_resposta:f.data_resposta,lembretes:f.lembretes}}
  function ensureRfq(rc){
    var e=db.rfqs.find(function(x){return x.rc===rc.Campo26});if(e)return {rfq:e.rfq,ja:true};
    var code='RFQ-'+rc.Campo26.replace('RC-','');
    db.rfqs.push({rfq:code,rc:rc.Campo26,item:rc.Campo27,qtd:rc.Campo28,valor:rc.Campo30,urgencia:rc.Campo29,data_necessidade:day(15),aprovador:rc.Campo42||'',solicitante:rc.Campo32,status:'Gerada',criada:now(0)});
    log(code,'RFQ gerada','RFQ criada a partir da '+rc.Campo26+'.');return {rfq:code,ja:false};
  }
  function propsOf(r){return db.props.filter(function(p){return p.rfq===r})}

  /* ---------------- 8162 · Alçada ---------------- */
  NXM.handlers['8162']=function(p){
    if(p.acao==='Aprovar'||p.acao==='Reprovar'){
      var rc=db.rcs.find(function(x){return x.Campo26===p.chave||x.Chave===p.chave});
      if(!rc)return bad('RC não encontrada.');
      rc.Campo33=p.acao==='Aprovar'?'Aprovado':'Reprovado';rc.Campo42=p.aprovador;rc.Campo50=p.aprovador;rc.Campo56=p.motivo||'';
      if(p.acao==='Aprovar')ensureRfq(rc);
      save();return {success:'true',ok:'S'};
    }
    return bad('ação desconhecida');
  };

  /* ---------------- 8195 · Central RFQ ---------------- */
  NXM.handlers['8195']=function(p){
    if(p.acao==='Listar'){
      var rfqs=db.rfqs.map(function(q){var f=db.forn.filter(function(x){return x.rfq===q.rfq}),oc=db.oc.find(function(o){return o.rfq===q.rfq});
        return {rfq:q.rfq,rc:q.rc,item:q.item,qtd:q.qtd,valor:q.valor,solicitante:q.solicitante,status:q.status,oc:oc?oc.oc:'',oc_status:oc?oc.status:'',convidados:f.length,respondidos:f.filter(function(x){return x.status==='Respondido'}).length,propostas:propsOf(q.rfq).length}});
      var sem=db.rcs.filter(function(r){return r.Campo33==='Aprovado'&&!db.rfqs.some(function(q){return q.rc===r.Campo26})}).map(function(r){return {rc:r.Campo26,item:r.Campo27,qtd:r.Campo28,valor:r.Campo30,solicitante:r.Campo32}});
      return ok({dados_json:JSON.stringify({rfqs:rfqs,rcs_sem_rfq:sem,templates:db.templates,config:db.config,contas_email:['compras@iagentics.com.br','rc-smtp@iagentics.com.br']})});
    }
    if(p.acao==='GerarRFQ'){var rc=db.rcs.find(function(x){return x.Campo26===p.chaveRC});if(!rc)return bad('RC não encontrada.');var r=ensureRfq(rc);save();return ok({rfq:r.rfq,ja_existia:r.ja?'S':'N'})}
    if(p.acao==='Dossie'){
      var q=rfqOf(p.chaveRFQ);if(!q)return bad('RFQ não encontrada.');
      var oc=db.oc.find(function(o){return o.rfq===q.rfq});
      return ok({dossie_json:JSON.stringify({rfq:q,fornecedores:db.forn.filter(function(x){return x.rfq===q.rfq}).map(fornView),propostas:propsOf(q.rfq),timeline:db.timeline.filter(function(t){return t.rfq===q.rfq}).sort(function(a,b){return a.data<b.data?1:-1}),oc:oc||null})});
    }
    return bad('ação desconhecida: '+p.acao);
  };

  /* ---------------- 8451 · Sourcing (IA) ---------------- */
  NXM.handlers['8451']=function(p){
    if(p.acao==='Convidar Fornecedor'){
      if(db.forn.some(function(f){return f.rfq===p.chaveRFQ&&f.email===p.email}))return bad('Fornecedor já convidado.');
      var c=nid();db.forn.push({chave:c,rfq:p.chaveRFQ,nome:p.nome,tipo:p.tipo||'mercado',email:p.email,status:'Convidado',data_convite:now(0),data_resposta:'',lembretes:0,token:'tok-'+c});
      log(p.chaveRFQ,'Convite','Convite enviado para '+p.nome+' ('+p.email+').','Operador');save();return {success:'true',ok:'S'};
    }
    if(p.acao==='Sugerir Fornecedores'||p.acao==='Buscar Fornecedor IA'){
      var termo=(p.termo||p.busca||'').toLowerCase();
      var base=[{nome:'Dell Brasil',tipo:'cliente',email:'vendas@dell-empresas.example',motivo:'Fornecedor recorrente de equipamentos com bom histórico de entrega.',compativel_rc:true},{nome:'Kabum Empresas',tipo:'mercado',email:'b2b@kabum.example',motivo:'Preço competitivo em periféricos e monitores.',compativel_rc:true},{nome:'Papelaria Central',tipo:'mercado',email:'',motivo:'Atende materiais de escritório, mas não confirma o item da RC.',compativel_rc:false,alerta:'Pode não atender aos requisitos da RC'}];
      var l=termo?base.filter(function(x){return (x.nome+x.motivo).toLowerCase().indexOf(termo.split(' ')[0])>-1}).concat(termo?[]:[]):base;
      return ok({sugestoes_json:JSON.stringify(l.length?l:base),fornecedores:l.length?l:base,sugestoes:l.length?l:base,aviso:''});
    }
    return bad('ação desconhecida: '+p.acao);
  };

  /* ---------------- 8495 · Operações de cotação ---------------- */
  function mapa(rfq){
    var cfg=db.config,ps=propsOf(rfq),pmax=Number(cfg.prazo_max_entrega)||0,pags=String(cfg.prazos_pagamento_aceitos||'').split(',').map(Number).filter(Boolean);
    var minP=Math.min.apply(null,ps.map(function(x){return Number(x.preco)})),minZ=Math.min.apply(null,ps.map(function(x){return Number(x.prazo)}));
    var rows=ps.map(function(x){
      var f=db.forn.find(function(z){return z.chave===x.chave_fornecedor})||{},dias=parseInt(x.condicao,10)||0;
      var sp=Math.round(100*minP/Number(x.preco)),sz=Math.round(100*minZ/Number(x.prazo)),sc=Math.min(100,40+dias);
      var cp=!pmax||Number(x.prazo)<=pmax,cg=!pags.length||pags.indexOf(dias)>-1;
      var score=Math.round((sp*cfg.peso_preco+sz*cfg.peso_prazo+sc*cfg.peso_condicoes)/100);
      return {chave:x.chave,fornecedor:f.nome||'',preco:Number(x.preco),prazo:Number(x.prazo),condicao:x.condicao,score_preco:sp,score_prazo:sz,score_cond:sc,score:score,conforme_prazo:cp,conforme_pagamento:cg,conforme:cp&&cg,moeda:'BRL'};
    });
    var best=rows.filter(function(r){return r.conforme}).sort(function(a,b){return b.score-a.score})[0]||rows.sort(function(a,b){return b.score-a.score})[0];
    return {encerrada:false,propostas:rows,recomendada:best?best.chave:'',recomendada_fornecedor:best?best.fornecedor:'',parecer:best?best.fornecedor+' combina o melhor equilíbrio entre preço, prazo e condição de pagamento dentro das regras configuradas.':'',riscos:rows.filter(function(r){return !r.conforme}).map(function(r){return r.fornecedor+' fora das regras de aceite.'}),regras:{min_cotacoes:cfg.min_cotacoes,cotacoes_recebidas:rows.length,min_atingido:rows.length>=cfg.min_cotacoes,prazo_max_entrega:cfg.prazo_max_entrega,prazos_pagamento_aceitos:pags}};
  }
  NXM.handlers['8495']=function(p){
    var a=p.acao;
    if(a==='FUP'){var f=db.forn.find(function(x){return x.chave===p.chaveFornecedorRFQ});if(!f)return bad('Convite não encontrado.');f.lembretes+=1;log(f.rfq,'Lembrete','Lembrete enviado a '+f.nome+'.');save();return {success:'true',ok:'S'}}
    if(a==='EnviarNegociacao'){var g=db.forn.find(function(x){return x.chave===p.chaveFornecedorRFQ});if(!g)return bad('Convite não encontrado.');log(g.rfq,'Negociação','E-mail enviado a '+g.nome+': '+p.assunto,'Operador');save();return ok({anexo:p.anexo_b64?'S':'N'})}
    if(a==='MapaComparativo'){if(!propsOf(p.chaveRFQ).length)return bad('Sem propostas para comparar.');return ok({mapa_json:JSON.stringify(mapa(p.chaveRFQ))})}
    if(a==='AprovarCotacao'){
      var q=rfqOf(p.chaveRFQ),pr=db.props.find(function(x){return x.chave===p.chaveProposta});if(!q||!pr)return bad('Proposta não encontrada.');
      var rec=propsOf(q.rfq).length;if(rec<db.config.min_cotacoes&&p.forcar!=='S')return bad('Número mínimo de cotações não atingido ('+rec+'/'+db.config.min_cotacoes+').',{min_nao_atingido:'S'});
      var vn=Number(p.valorNegociado)||Number(pr.preco),eco=Number(pr.preco)-vn;
      propsOf(q.rfq).forEach(function(x){x.status=x.chave===pr.chave?'Vencedora':'Nao selecionada'});
      pr.valor_negociado=String(vn.toFixed(2));pr.economia=String(eco.toFixed(2));pr.economia_pct=String((eco/Number(pr.preco)*100).toFixed(1));pr.motivo_aprovacao=p.motivo;q.status='Cotação Aprovada';
      var f2=db.forn.find(function(x){return x.chave===pr.chave_fornecedor})||{};
      log(q.rfq,'Aprovação','Cotação aprovada: '+f2.nome+' por R$ '+vn.toFixed(2)+'.',p.aprovador);save();
      return ok({vencedora:pr.chave,fornecedor:f2.nome,precoOriginal:Number(pr.preco),valorNegociado:vn,economia:eco,economiaPct:eco/Number(pr.preco)*100});
    }
    if(a==='EmpacotarOC'){
      var q2=rfqOf(p.chaveRFQ),v=q2&&propsOf(q2.rfq).find(function(x){return x.status==='Vencedora'});if(!v)return bad('Aprove uma cotação antes de gerar a OC.');
      var f3=db.forn.find(function(x){return x.chave===v.chave_fornecedor})||{};var code='OC-'+q2.rfq.replace('RFQ-','');
      db.oc.push({oc:code,rfq:q2.rfq,status:'OC Gerada',fornecedor:f3.nome,valor:v.valor_negociado||v.preco,gerada_em:now(0),enviada_em:'',resposta_erp:'',payload:JSON.stringify({oc:code,rfq:q2.rfq,rc:q2.rc,fornecedor:f3.nome,item:q2.item,qtd:q2.qtd,valor:v.valor_negociado||v.preco,condicao:v.condicao,prazo_dias:v.prazo},null,1)});
      log(q2.rfq,'OC gerada',code+' gerada.',p.aprovador||'Operador');save();return ok({oc:code,chaveOC:nid(),status:'OC Gerada'});
    }
    if(a==='EnviarERP'){
      var o=db.oc.find(function(x){return x.oc===p.chaveOC});if(!o)return bad('OC não encontrada.');
      if(!db.config.erp_endpoint){o.status='Aguardando integração ERP';save();return {ok:'N',status:'Aguardando integração ERP — configure o endpoint em Configurações de RFQ.'}}
      o.status='Enviada ao ERP';o.enviada_em=now(0);o.resposta_erp='200 OK';log(o.rfq,'ERP',o.oc+' enviada ao ERP.');save();return ok({status:'Enviada ao ERP'});
    }
    if(a==='InsightsNegociacao'){
      var ev=db.timeline.filter(function(t){return t.rfq===p.chaveRFQ&&/Negocia|Lembrete|Resposta/.test(t.tipo)});if(!ev.length)return ok({sem_dados:'S'});
      return ok({eventos_considerados:ev.length,insights_json:JSON.stringify({resumo:'Fornecedor respondeu dentro do prazo e sinaliza abertura para negociar valor.',sinais_identificados:['Resposta rápida ao convite','Proposta abaixo do valor estimado'],recomendacao_proxima_acao:'Solicitar desconto de 3% a 5% em troca de pagamento em 28 dias.',faixa_valor_sugerida:{min:24900,max:25500,justificativa:'Histórico de preço de referência do catálogo.'},risco:{nivel:'baixo',motivo:'Fornecedor recorrente com boa avaliação.'},rascunho_proxima_mensagem:{assunto:'Re: Cotação '+p.chaveRFQ,mensagem:'Olá! Obrigado pela proposta. Conseguimos avançar hoje se houver ajuste de valor para R$ 25.200,00.'}})});
    }
    if(a==='SalvarTemplate'){
      if(p.excluir==='S'){db.templates=db.templates.filter(function(t){return t.chave!==p.chave});save();return ok()}
      var t=p.chave&&db.templates.find(function(x){return x.chave===p.chave});
      if(t){t.nome=p.nome;t.categoria=p.categoria;t.assunto=p.assunto;t.corpo=p.corpo;t.ativo=p.ativo||'S'}else db.templates.push({chave:nid(),nome:p.nome,categoria:p.categoria||'Geral',assunto:p.assunto,corpo:p.corpo,ativo:'S'});
      save();return ok();
    }
    if(a==='SalvarConfigRFQ'){Object.keys(p).forEach(function(k){if(k!=='acao')db.config[k]=p[k]});save();return ok()}
    return bad('ação desconhecida: '+a);
  };

  /* ---------------- 8474 · Portal do Fornecedor ---------------- */
  NXM.handlers['8474']=function(p){
    var f=db.forn.find(function(x){return x.token===p.t});
    if(!f)return bad('Convite não encontrado ou expirado.');
    var q=rfqOf(f.rfq),pr=db.props.find(function(x){return x.chave_fornecedor===f.chave});
    if(p.acao==='carregar'){
      var base={rfq:f.rfq,fornecedor:f.nome,item:q.item,qtd:q.qtd,urgencia:q.urgencia,data_necessidade:q.data_necessidade,prazo_resposta:day(db.config.prazo_resposta),campos_extras_config:'[]',proposta_existente:pr?'S':'N'};
      if(pr)Object.assign(base,{p_data:pr.data,p_preco:pr.preco,p_prazo:pr.prazo,p_condicao:pr.condicao,p_obs:pr.obs,p_moeda:'BRL',p_unidade:'UN',p_campos_extras:'{}'});
      return ok(base);
    }
    if(p.acao==='enviar_proposta'){
      if(q.status==='Cotação Aprovada')return bad('Cotação encerrada.');
      var upd=!!pr;
      if(pr){pr.preco=p.preco;pr.prazo=p.prazo;pr.condicao=p.condicao;pr.obs=p.obs;pr.data=now(0)}
      else{db.props.push({chave:nid(),rfq:f.rfq,chave_fornecedor:f.chave,preco:p.preco,prazo:p.prazo,condicao:p.condicao,obs:p.obs||'',status:'Recebida',anexos:p.anexo_nome?[{nome:p.anexo_nome,url:'#'}]:[],data:now(0)})}
      f.status='Respondido';f.data_resposta=now(0);log(f.rfq,'Resposta','Proposta '+(upd?'atualizada':'recebida')+' de '+f.nome+'.',f.nome);save();
      return ok({atualizada:upd?'S':'N',anexo:p.anexo_b64?'S':'N'});
    }
    return bad('ação desconhecida');
  };
  NXM.token=function(nome){var f=db.forn.find(function(x){return x.nome===nome});return f&&f.token};
  NXM.tokens=function(){return db.forn.map(function(f){return {nome:f.nome,rfq:f.rfq,status:f.status,token:f.token}})};

  /* ---------------- 8238 · Formulário de RC / MIA ---------------- */
  NXM.handlers['8238']=function(p){
    var c=p.case;
    if(c==='renovar_sessao')return {ok:true,context_token:'ctx-'+Date.now()};
    if(c==='buscar_catalogo'){var t=(p.termo||'').toLowerCase();return {ok:true,resultados:db.catalogo.filter(function(x){return (x.descricao+x.codigo).toLowerCase().indexOf(t)>-1})}}
    if(c==='consultar_cnpj'){var d=String(p.cnpj||'').replace(/\D/g,'');if(d.length!==14)return {ok:true,invalido:true};var n=db.fornecedoresCadastrados[d];return {ok:true,cadastrado:!!n,fornecedor:!!n,nome:n||''}}
    if(c==='mia_chat'){
      var ms=p.mensagens||[],last=(ms[ms.length-1]||{}).texto||'',u=ms.filter(function(m){return m.role==='user'}).length;
      if(u<2)return {ok:true,tipo:'pergunta',mensagem:u===1&&/notebook|computador|monitor/i.test(last)?'Boa. Quantas unidades e para quando você precisa? Se tiver um valor estimado por unidade, me diga também.':'Entendi. Pode me dizer a quantidade, o prazo e a área que vai usar?'};
      return {ok:true,tipo:'preenchido',resumo:'Certo: 10 notebooks para o time de vendas, urgência média. Preenchi o formulário para você revisar.',campos:{autocategoria:'7988',item:'Notebook Dell Latitude 5440 16GB/512GB',quantidade:'10',unidade:'UN',valor_estimado:'4850.00',urgencia:'media',data_necessidade:day(21),justificativa:'Renovação de equipamentos do time de vendas, com máquinas atuais acima de 5 anos.'}};
    }
    if(c==='submit_rc'){
      var pl=p.payload||{};
      if(pl.autocategoria==='7983'){var cli=nid();return {ok:true,tipo:'fornecedor',fornecedor_cadastrado:true,duplicado:false,cliente_key:cli}}
      var its=(pl.itens||[]);if(!pl.justificativa||pl.justificativa.trim().length<20)return {ok:false,invalido:true,motivos:[{item:its[0]&&its[0].item||'Justificativa',motivo:'Descrição insuficiente para avaliação.',perguntas:['Qual o uso previsto do item?','Existe especificação mínima?']}]};
      var total=its.reduce(function(s,i){return s+(NX_num(i.valor_estimado)*NX_num(i.quantidade||1))},0);var codes=[];
      its.forEach(function(it,ix){
        var code='RC-2026-'+String(415+db.rcs.length+ix).padStart(4,'0');codes.push(code);
        db.rcs.push({Chave:nid(),Campo26:code,Campo27:it.item,Campo28:String(it.quantidade||'1'),Campo29:({baixa:'Baixa',media:'Média',alta:'Alta',critica:'Crítica'})[pl.urgencia]||'Média',Campo30:String(NX_num(it.valor_estimado)*NX_num(it.quantidade||1)),Campo31:pl.centro_custo||'Geral',Campo32:'Ronaldo Bueno',Campo33:'Aberto',Campo54:JSON.stringify({requisicao_valida:true,categoria:it.categoria_item||pl.categoria_nome||'Compras',urgencia_avaliada:pl.urgencia||'media',comprador_sugerido:'Marina Duarte',fornecedores_sugeridos:[],perguntas_pendentes:[],resumo_para_comprador:'Requisição classificada automaticamente na abertura.',dentro_alcada:total<20000,nivel_aprovacao_necessario:total<20000?'Comprador':'Gerente da área',recomendacao:'aprovar',justificativa:'Análise automática na abertura.',cadeia_escalonamento:['Comprador','Gerente da área'],condicoes_sugeridas:[],riscos:[]}),Campo55:now(0),Campo51:'ronaldo.bueno@iagentics.com.br'});
      });
      save();
      return {ok:true,tipo:'rc',rc_code:codes[0],itens:codes.map(function(x){return {rc_code:x}}),chamado_aberto:true,chamado_referencia:'CH-'+(20000+db.rcs.length),analise:{categoria:pl.categoria_nome||'Compras',nivel_aprovacao_necessario:total<20000?'Comprador':'Gerente da área',resumo_para_comprador:'Requisição registrada e enviada para classificação por alçada.',itens_sem_cadastro:its.filter(function(i){return i.sem_cadastro}).map(function(i){return i.item})}};
    }
    return {ok:false,error:'case desconhecido: '+c};
  };
  function NX_num(v){if(v==null||v==='')return 0;if(typeof v==='number')return v;var s=String(v);if(s.indexOf(',')>-1)s=s.replace(/\./g,'').replace(',','.');var n=parseFloat(s);return isNaN(n)?0:n}

  /* ---------------- 8704 · Torre de Controle ---------------- */
  NXM.handlers['8704']=function(p){
    var crit=[];
    db.rcs.filter(function(r){return r.Campo29==='Crítica'&&r.Campo33!=='Aprovado'&&r.Campo33!=='Reprovado'}).forEach(function(r){crit.push({tipo:'RC',chave:r.Campo26,detalhe:'RC crítica aguardando aprovação: '+r.Campo27})});
    db.forn.filter(function(f){return f.status==='Convidado'&&f.lembretes>=1}).forEach(function(f){crit.push({tipo:'RFQ',chave:f.rfq,detalhe:f.nome+' sem resposta após '+f.lembretes+' lembrete(s).'})});
    db.oc.filter(function(o){return o.status!=='Enviada ao ERP'}).forEach(function(o){crit.push({tipo:'OC',chave:o.oc,detalhe:'OC gerada e ainda não enviada ao ERP.'})});
    return {rc:{total:db.rcs.length},rfq:{total:db.rfqs.length},oc:{total:db.oc.length},criticos:crit};
  };

  /* ---------------- roteador ---------------- */
  NXM.on=function(id,acao,fn){var prev=NXM.handlers[id];NXM.handlers[id]=function(p){if((p.acao||p.case)===acao)return fn(p,db,save);return prev?prev(p):{ok:'N',erro:'sem handler'}}};
  w.NX_MOCK=function(url,payload){
    var m=String(url).match(/__URL_(\d+)__/);
    var h=m&&NXM.handlers[m[1]];
    if(!h)return {ok:'N',erro:'mock sem handler para '+url};
    try{var r=h(payload||{});save();return r}catch(e){return {ok:'N',erro:'mock: '+e.message}}
  };
})(window);
