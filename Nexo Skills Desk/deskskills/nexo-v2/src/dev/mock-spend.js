/* mock do Spend (só dev): ?state=noia faz a IA falhar; padrão devolve análise de IA */
(function(w){
  var q=w.location.search,t=/[?&]theme=(\w+)/.exec(q);
  if(t)document.documentElement.setAttribute('data-theme',t[1]);
  w.NXM.handlers['8197']=function(p){
    if(/state=noia/.test(q))return {ok:'N',erro:'IA indisponível'};
    return {ok:'S',oportunidades_economia:['Negociar contrato anual de equipamentos com a Dell Brasil: 4 pedidos em 4 meses somam R$ 371,8 mil.','Padronizar o modelo de notebook para ganhar escala e reduzir custo de suporte.'],riscos_identificados:['Dependência de um único fornecedor em TI e Tecnologia.','Serviços profissionais sem concorrência registrada no período.'],relatorio_executivo:'O gasto do período soma '+p.total.toLocaleString('pt-BR',{style:'currency',currency:'BRL'})+' em '+p.pedidos+' pedidos. TI e Tecnologia lidera a participação e concentra a maior parte do volume em um único fornecedor.\n\nRecomenda-se abrir cotação competitiva para equipamentos no próximo ciclo e formalizar um contrato guarda-chuva para serviços recorrentes.'};
  };
})(window);
