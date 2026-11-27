/* mock extra da Torre (só dev). Estados: ?state=vazio | erro | load | cheio ; ?theme=dark|light */
(function(w){
  var q=w.location.search,NXM=w.NXM,t=/[?&]theme=(\w+)/.exec(q);
  if(t)document.documentElement.setAttribute('data-theme',t[1]);
  if(/state=load/.test(q))w.NX_LAG=1e6;
  var orig=NXM.handlers['8704'];
  NXM.handlers['8704']=function(p){
    if(/state=erro/.test(q))return {ok:'N',erro:'Não foi possível consultar as tabelas do Nexo. Tente novamente em instantes.'};
    var r=orig(p);
    if(/state=vazio/.test(q))r.criticos=[];
    if(/state=cheio/.test(q)){
      /* formato completo que o Maestro 8704 real devolve: tipos por extenso, dias, por_status e gerado_em */
      r={ok:'S',erro:'',rc:{total:38,por_status:{Aberto:14,'Aguardando aprovação':6,Aprovado:15,Reprovado:3}},rfq:{total:19,por_status:{Gerada:7,'Cotação Aprovada':12}},oc:{total:9,por_status:{'OC Gerada':3,'Enviada ao ERP':5,'Erro ERP':1}},
        criticos:[
          {tipo:'RC parada',chave:'RC-2026-0388',dias:14,detalhe:'Carla Menezes - 14 dias'},
          {tipo:'OC com erro no ERP',chave:'OC-2026-0391',dias:0,detalhe:'Falha de autenticação no endpoint do ERP (HTTP 401).'},
          {tipo:'RC parada',chave:'RC-2026-0402',dias:9,detalhe:'Ana Ribeiro - 9 dias'},
          {tipo:'RC parada',chave:'RC-2026-0409',dias:6,detalhe:'Diego Farias - 6 dias'},
          {tipo:'RFQ',chave:'RFQ-2026-0401',dias:0,detalhe:'Pichau Corporativo sem resposta após 2 lembretes.'},
          {tipo:'RC parada',chave:'RC-2026-0411',dias:5,detalhe:'Bruno Tavares - 5 dias'}
        ],gerado_em:new Date().toISOString().slice(0,10)+' 14:32:07'};
    }
    return r;
  };
})(window);
