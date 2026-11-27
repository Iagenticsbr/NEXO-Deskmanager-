/* mock extra da Alçada (só dev). Estados: ?state=vazio | inv | erro (falha na decisão) */
(function(w){
  var q=w.location.search,NXM=w.NXM,db=NXM.db();
  var ago=function(d){return new Date(Date.now()-d*864e5).toISOString().slice(0,16).replace('T',' ')};
  /* idades variadas para o indicador de dias (só nas RCs ainda abertas) */
  var idade={'101':6,'102':3,'103':0};
  db.rcs.forEach(function(r){
    if(idade[r.Chave]!=null&&r.Campo33!=='Aprovado'&&r.Campo33!=='Reprovado')r.Campo55=ago(idade[r.Chave]);
    if(r.Chave==='101'&&r.Campo54){var ia=JSON.parse(r.Campo54);ia.responsavel_time={responsavel_nome:'Marina Duarte',responsavel_email:'marina.duarte@iagentics.com.br',time:'Compras Corporativas'};r.Campo54=JSON.stringify(ia)}
  });
  var base=NXM.rcListBody;
  NXM.rcListBody=function(){
    if(/state=vazio/.test(q))return {root:[],total:'0'};
    var b=base();
    if(/state=inv/.test(q))b.root=b.root.concat([{Chave:'107',Campo26:'RC-2026-0416',Campo27:'Coisas para o evento de fim de ano',Campo28:'0',Campo29:'Alta',Campo30:'12000.00',Campo31:'Marketing',Campo32:'Bruno Tavares',Campo33:'Aberto',Campo55:ago(1),Campo54:JSON.stringify({requisicao_valida:false,motivo_invalidez:'Item genérico e sem quantidade. Detalhe quais materiais serão comprados (banners, brindes, buffet) e a quantidade de cada um.',categoria:'Marketing e Eventos',urgencia_avaliada:'media',perguntas_pendentes:['Quais itens compõem o pedido?','Qual a data do evento?']})}]);
    return b;
  };
  var orig=NXM.handlers['8162'];
  NXM.handlers['8162']=function(p){
    if(/state=erro/.test(q)&&(p.acao==='Aprovar'||p.acao==='Reprovar'))return {ok:'N',erro:'Não foi possível registrar a decisão. O serviço de aprovação não respondeu.'};
    return orig(p);
  };
})(window);
