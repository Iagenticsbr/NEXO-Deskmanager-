/* NEXO v2 — mock do Maestro 8276 (Configurações). SÓ DESENVOLVIMENTO. Carregar depois de mock-store.js.
   Ações: CarregarConfigAlcada, SalvarConfigAlcada, EnviarEmailTeste, CarregarConfigRFQ, SalvarConfigRFQ, MasterData(sub_acao).
   A config de RFQ lê/grava db.config (a mesma que a Central RFQ usa). Falha de salvamento: window.NX_FAIL_SAVE=true. */
(function(w){
  'use strict';
  if(!w.NXM)return;
  var NXM=w.NXM;
  var ok=function(o){return Object.assign({ok:'S',erro:''},o||{})};
  var st=function(db){
    if(!db.cfg8276){
      var J=JSON.stringify;
      db.cfg8276={senha:'S',row:{Chave:'1',
        Campo26:'S',Campo27:J([{categoria:'TI e Tecnologia',limite:'50000',aprovador:'Rogério Camargo'},{categoria:'Facilities e Infraestrutura',limite:'30000',aprovador:'Patrícia Lemos'},{categoria:'Marketing e Eventos',limite:'20000',aprovador:'Fábio Nogueira'}]),
        Campo28:'N',Campo29:J([{equipe:'Compras Corporativas',aprovador:'Marina Duarte'},{equipe:'Compras de TI',aprovador:'Rogério Camargo'}]),
        Campo30:'S',Campo42:'2500',Campo31:J(['Administrativo e Escritorio','RH e Treinamento']),
        Campo32:J([{nome:'Marina Duarte',cargo:'Compradora sênior',vinculo:'Compras Corporativas',alcada:'15000',escalar:'Rogério Camargo'},{nome:'Rogério Camargo',cargo:'Gerente de TI',vinculo:'TI e Tecnologia',alcada:'50000',escalar:'Helena Vasconcelos'},{nome:'Patrícia Lemos',cargo:'Gerente de Facilities',vinculo:'Facilities e Infraestrutura',alcada:'30000',escalar:'Helena Vasconcelos'},{nome:'Helena Vasconcelos',cargo:'Diretora administrativa',vinculo:'Diretoria',alcada:'250000',escalar:'Conselho'}]),
        Campo33:'S',Campo43:'20000',Campo44:'100000',
        Campo35:'smtp.iagentics.com.br',Campo4:'587',Campo36:'TLS',Campo37:'compras@iagentics.com.br',Campo39:'Nexo Compras <compras@iagentics.com.br>'}};
    }
    if(!db.md)db.md={erp_endpoint:'',erp_mapeamento:'{}',erp_auth:false,sync:null};
    return db.cfg8276;
  };
  var map={alcada_categoria_ativo:'Campo26',alcada_categoria_regras:'Campo27',alcada_equipe_ativo:'Campo28',alcada_equipe_regras:'Campo29',auto_aprovacao_ativo:'Campo30',auto_valor_limite:'Campo42',auto_aprovacao_categorias:'Campo31',aprovadores:'Campo32',escalonamento_valor_ativo:'Campo33',escalonamento_valor_minimo:'Campo43',escalonamento_valor_maximo:'Campo44',smtp_host:'Campo35',smtp_porta:'Campo4',smtp_seguranca:'Campo36',smtp_usuario:'Campo37',smtp_remetente:'Campo39'};

  NXM.on('8276','CarregarConfigAlcada',function(p,db){var c=st(db);return ok({senha_definida:c.senha,cfg_json:JSON.stringify(c.row)})});
  NXM.on('8276','SalvarConfigAlcada',function(p,db){
    if(w.NX_FAIL_SAVE)return {ok:'N',erro:'Falha ao gravar a configuração.'};
    var c=st(db);Object.keys(map).forEach(function(k){if(p[k]!==undefined)c.row[map[k]]=String(p[k])});
    if(p.smtp_senha)c.senha='S';return ok();
  });
  NXM.on('8276','EnviarEmailTeste',function(p){
    if(!p.smtp_host)return {ok:'N',erro:'Servidor SMTP não informado.'};
    if(/falha/i.test(p.smtp_host))return {ok:'N',erro:'Conexão recusada pelo servidor '+p.smtp_host+'.'};
    return ok({destino:p.destino});
  });
  NXM.on('8276','CarregarConfigRFQ',function(p,db){
    var c=db.config;
    return ok({contas_email:['compras@iagentics.com.br','rc-smtp@iagentics.com.br'],cfg_json:JSON.stringify({Campo26:c.email_envio,Campo1:c.prazo_resposta,Campo2:c.min_cotacoes,Campo3:c.peso_preco,Campo4:c.peso_prazo,Campo5:c.peso_condicoes,Campo6:c.fup_intervalo,Campo7:c.fup_max,Campo9:c.prazo_max_entrega,Campo30:c.prazos_pagamento_aceitos,Campo31:c.regras_aceite,Campo29:c.instrucoes_mapa})});
  });
  NXM.on('8276','SalvarConfigRFQ',function(p,db){
    if(w.NX_FAIL_SAVE)return {ok:'N',erro:'Falha ao gravar a configuração de RFQ.'};
    ['prazo_resposta','min_cotacoes','peso_preco','peso_prazo','peso_condicoes','fup_intervalo','fup_max'].forEach(function(k){if(p[k]!==undefined)db.config[k]=Number(p[k])||0});
    ['email_envio','prazo_max_entrega','prazos_pagamento_aceitos','regras_aceite','instrucoes_mapa'].forEach(function(k){if(p[k]!==undefined)db.config[k]=p[k]});
    return ok();
  });
  var u8=function(s){return btoa(unescape(encodeURIComponent(s)))};
  var d8=function(b){try{return decodeURIComponent(escape(atob(b)))}catch(e){return ''}};
  NXM.on('8276','MasterData',function(p,db){
    st(db);var m=db.md,sa=p.sub_acao;
    if(sa==='carregar')return {ok:true,total_itens:db.catalogo.length,total_ativos:db.catalogo.length,ultimo_sync:m.sync,erp_endpoint:m.erp_endpoint,erp_mapeamento:m.erp_mapeamento,erp_auth_definido:m.erp_auth};
    if(sa==='baixar_modelo')return {ok:true,nome_arquivo:'modelo_masterdata_nexo.csv',arquivo_base64:u8('codigo;descricao;categoria;subcategoria;unidade;preco_referencia;moeda;fornecedor_padrao;ncm;conta_contabil;ativo;palavras_chave\r\nNB-5440;Notebook Dell Latitude 5440;TI e Tecnologia;Notebooks;UN;4850.00;BRL;Dell Brasil;84713012;1.2.03;S;notebook laptop\r\n')};
    if(sa==='upload'){
      if(p.formato==='xlsx'){var n=db.catalogo.length;db.catalogo.push({codigo:'XLS-001',descricao:'Item importado da planilha',categoria:'Administrativo e Escritorio',unidade:'UN',preco_referencia:'10.00'});m.sync={quando:new Date().toISOString().slice(0,16).replace('T',' '),fonte:'planilha',processados:1,falhos:0};return {ok:true,processados:1,falhos:0,detalhes_falhas:[]}}
      var ls=d8(p.arquivo_b64).split(/\r?\n/).filter(function(x){return x.trim()}).slice(1),falhas=[],okn=0;
      ls.forEach(function(l,i){var c=l.split(/[;,]/);if(!c[0]||!c[1]){falhas.push({indice:i,motivo:'código e descrição são obrigatórios'});return}okn++;db.catalogo.push({codigo:c[0],descricao:c[1],categoria:c[2]||'',unidade:c[4]||'UN',preco_referencia:c[5]||''})});
      m.sync={quando:new Date().toISOString().slice(0,16).replace('T',' '),fonte:'planilha',processados:okn,falhos:falhas.length};
      return {ok:true,processados:okn,falhos:falhas.length,detalhes_falhas:falhas};
    }
    if(sa==='salvar_config_erp'){m.erp_endpoint=p.erp_endpoint||'';m.erp_mapeamento=p.erp_mapeamento||'{}';if(p.erp_auth)m.erp_auth=true;return {ok:true}}
    if(sa==='sincronizar_erp'){
      if(!m.erp_endpoint)return {ok:false,erro:'Endpoint do ERP não configurado.'};
      m.sync={quando:new Date().toISOString().slice(0,16).replace('T',' '),fonte:m.erp_endpoint,processados:12,falhos:1};return {ok:true,processados:12,falhos:1};
    }
    return {ok:false,erro:'sub_acao desconhecida'};
  });
})(window);
