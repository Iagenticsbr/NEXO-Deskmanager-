
var MAESTRO_URL="https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8162.A7h0Y5TLseFdfD8KPR3IzpUGyKkeDfGLMFUromEZuBp2ag2nt6Irgx9nBP4RhCTZ";
function verAnalise(chave){
var c=DADOS.find(function(x){ return String(x.Chave)===String(chave); });
if(!c || !c.Campo54) return;
try{
var ia=JSON.parse(c.Campo54);
var data=mapearParaRender(c.Campo26, ia, c.Campo30);
render(c.Campo26, data);
}catch(e){ mostrarErro(document.getElementById('resultados'), 'Não foi possível interpretar a análise salva.'); }
}
function mapearParaRender(chave, ia, valorEstimado){
var isDentro=(ia.dentro_alcada===true || String(ia.dentro_alcada||'').toLowerCase()==='sim' || String(ia.dentro_alcada||'').toLowerCase()==='comprador');
var nivel=ia.nivel_aprovacao_necessario||ia.nivel_aprovacao||'Comprador';
var recomendacao=(ia.recomendacao||'aprovar_com_ressalvas').toLowerCase().replace(/ /g,'_');
return {
classificacao:{ requisicao_valida:ia.requisicao_valida!==false, motivo_invalidez:ia.motivo_invalidez||'', categoria:ia.categoria||'Não classificado', subcategoria:ia.subcategoria||'', urgencia_avaliada:ia.urgencia_avaliada||'media', comprador_sugerido:ia.comprador_sugerido||'', fornecedores_sugeridos:ia.fornecedores_sugeridos||[], perguntas_pendentes:ia.perguntas_pendentes||[], resumo_para_comprador:ia.resumo_para_comprador||ia.justificativa||'' },
analise_alcada:{ dentro_alcada:isDentro, nivel_aprovacao_necessario:nivel, recomendacao:recomendacao, justificativa:ia.justificativa||'', cadeia_escalonamento:ia.cadeia_escalonamento||[], condicoes_sugeridas:ia.condicoes_sugeridas||[], riscos:ia.riscos||[] },
chamado:{ valor_estimado:valorEstimado||ia.valor_estimado||0 }
};
}
function item(k,v){ return '<div class="info"><div class="info-k">'+k+'</div><div class="info-v">'+v+'</div></div>'; }
function sec(title,inner){ return '<div class="sec-block"><div class="sec-title">'+title+'</div>'+inner+'</div>'; }
function lista(arr){ return '<ul>'+arr.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul>'; }
function barraDecisao(chave, suf){ return '<div class="decisao-bar"><input type="text" placeholder="Nome do aprovador" id="decisor_'+chave+suf+'"><input type="text" placeholder="Motivo / observacao (obrigatorio ao reprovar)" id="motivo_'+chave+suf+'"><button class="ok" onclick="decidir(\''+chave+'\', \'aprovado\', \''+suf+'\')">Aprovar</button><button class="perigo" onclick="decidir(\''+chave+'\', \'reprovado\', \''+suf+'\')">Reprovar</button></div><div id="pos_decisao_'+chave+suf+'"></div>'; }
function montarCorpo(chave, data){
var c=data.classificacao, a=data.analise_alcada;
var valida=c.requisicao_valida;
var statusBadge;
if(!valida) statusBadge='<span class="badge reprovado">Inválida — devolvida ao solicitante</span>';
else statusBadge='<span class="badge urg">Aguardando aprovação por alçada</span>';
var html='<div class="rep-head"><div><div class="rep-t">Registro '+esc(chave)+'</div><div class="rep-k">Classificação automática · Agente de Compras</div></div>'+statusBadge+'</div>';
if(!valida) html+='<div class="callout neg"><div class="cl-k">Motivo da invalidez</div><p>'+esc(c.motivo_invalidez)+'</p></div>';
var info=[];
info.push(item('Categoria', esc(c.categoria)+(c.subcategoria?' · '+esc(c.subcategoria):'')));
info.push(item('Urgência avaliada', badgeUrg(c.urgencia_avaliada)));
if(valida) info.push(item('Valor estimado', moeda(data.chamado.valor_estimado)));
if(c.comprador_sugerido) info.push(item('Comprador sugerido', esc(c.comprador_sugerido)));
if(valida && a){ info.push(item('Dentro da alçada', a.dentro_alcada?'<span class="badge ok">Sim</span>':'<span class="badge urg">Não — escalar</span>')); info.push(item('Nível de aprovação', esc(a.nivel_aprovacao_necessario))); }
html+='<div class="grid-info">'+info.join('')+'</div>';
if(valida && a){
var mapR={ aprovar:'Recomenda aprovar', aprovar_com_ressalvas:'Aprovar com ressalvas', reprovar:'Recomenda reprovar' };
var cls=(a.recomendacao==='aprovar')?'pos':((a.recomendacao==='reprovar')?'neg':'warn');
html+='<div class="callout '+cls+'"><div class="cl-k">Recomendação da análise</div><div class="cl-v">'+(mapR[a.recomendacao]||esc(a.recomendacao))+'</div>'+(a.justificativa?'<p>'+esc(a.justificativa)+'</p>':'')+'</div>';
}
if(a && a.cadeia_escalonamento && a.cadeia_escalonamento.length){ var nodes=a.cadeia_escalonamento.map(function(n){ return '<span class="node">'+esc(n)+'</span>'; }).join('<span class="arw">&rarr;</span>'); html+=sec('Cadeia de escalonamento','<div class="chain">'+nodes+'</div>'); }
if(c.fornecedores_sugeridos && c.fornecedores_sugeridos.length) html+=sec('Fornecedores sugeridos', lista(c.fornecedores_sugeridos));
if(a && a.condicoes_sugeridas && a.condicoes_sugeridas.length) html+=sec('Condições sugeridas', lista(a.condicoes_sugeridas));
if(a && a.riscos && a.riscos.length) html+=sec('Riscos identificados', a.riscos.map(function(r){ return '<div class="risco">'+esc(r)+'</div>'; }).join(''));
if(c.perguntas_pendentes && c.perguntas_pendentes.length) html+=sec('Pendências para o comprador', lista(c.perguntas_pendentes));
if(c.resumo_para_comprador) html+=sec('Resumo para o comprador', '<p>'+esc(c.resumo_para_comprador)+'</p>');
if(data.responsavel_time){ var r=data.responsavel_time; html+=sec('Aprovador responsável','<div class="aprovador"><div class="nome">'+esc(r.responsavel_nome)+'</div><div class="mail">'+esc(r.responsavel_email)+'</div><div class="obs">'+esc(r.time)+' · notificado por e-mail via integração Desk Manager</div></div>'); }
return { html:html, interativo:(valida && !!a) };
}
function render(chave, data){
var corpo=montarCorpo(chave, data);
var htmlFooter=corpo.html + (corpo.interativo ? barraDecisao(chave, '') : '');
var id='resultado_'+chave;
var bloco='<div id="'+id+'" class="card resultado">'+htmlFooter+'</div>';
var existente=document.getElementById(id);
if(existente) existente.outerHTML=bloco;
else document.getElementById('resultados').insertAdjacentHTML('afterbegin', bloco);
var htmlModal=corpo.html + (corpo.interativo ? barraDecisao(chave, '_m') : '');
abrirModal('Registro '+esc(chave), htmlModal);
}
function abrirModal(titulo, htmlCorpo){ document.getElementById('modal_titulo').innerHTML=titulo; document.getElementById('modal_body').innerHTML=htmlCorpo; document.getElementById('modal_overlay').classList.add('aberto'); document.body.style.overflow='hidden'; }
function fecharModal(){ document.getElementById('modal_overlay').classList.remove('aberto'); document.body.style.overflow=''; }
var MSG_RC={aprovada:'Requisição de compras aprovada',reprovada:'Requisição de compras reprovada'};
function toastMsg(texto,tipo){var id='toast_'+Math.random().toString(36).slice(2);var cls=(tipo==='erro')?'banner-erro':'banner-erro';var cor=(tipo==='erro')?'':'style="background:var(--ok-soft);border-color:rgba(0,155,58,.3);color:#0b6b2e"';document.body.insertAdjacentHTML('beforeend','<div class="'+cls+'" '+cor+' id="'+id+'" style="position:fixed;bottom:24px;left:50%;transform:translateX(-50%);z-index:200;max-width:90vw;box-shadow:0 10px 30px rgba(6,14,40,.18)"><span>'+esc(texto)+'</span><button class="fechar" onclick="document.getElementById(\''+id+'\').remove()">×</button></div>');setTimeout(function(){var e=document.getElementById(id);if(e)e.remove();},4200);}
document.addEventListener('keydown', function(e){ if(e.key==='Escape') fecharModal(); });
function btnsDec(chave,suf,dis){var b=document.getElementById('pos_decisao_'+chave+suf);if(!b||!b.parentNode)return;[].forEach.call(b.parentNode.querySelectorAll('.decisao-bar button'),function(x){x.disabled=dis});}
async function decidir(chave, decisao, suf){
suf=suf||'';
var decisor=document.getElementById('decisor_'+chave+suf).value||'';
if(!decisor.trim()){
mostrarErro(document.getElementById('pos_decisao_'+chave+suf), 'Informe o nome do aprovador.');
return;
}
var registro=null;
var registroIdx=-1;
for(var i=0;i<DADOS.length;i++){
if(DADOS[i].Campo26===chave || DADOS[i].Chave===chave){
registro=DADOS[i];
registroIdx=i;
break;
}
}
btnsDec(chave,suf,true);
var boxAtual=document.getElementById('pos_decisao_'+chave+suf);
if(boxAtual) boxAtual.innerHTML='<div class="loading-linha">enviando decisão ao Maestro…</div>';
var motivo=((document.getElementById('motivo_'+chave+suf)||{}).value||'').trim();
if(decisao==='reprovado' && !motivo){mostrarErro(document.getElementById('pos_decisao_'+chave+suf),'Informe o motivo da reprovacao.');return;}
var payload={
acao: decisao==='aprovado' ? 'Aprovar' : 'Reprovar',
decisao: decisao,
aprovador: decisor,
motivo: motivo,
chave: chave,
registro: registro || {}
};
try{
var resp=await fetch(MAESTRO_URL,{
method:'POST',
headers:{ 'Content-Type':'application/json' },
body:JSON.stringify(payload)
});
var data=await resp.json().catch(function(){return {}});var errBack=(data&&(data.erro||(data.ok==='N'?'Falha ao registrar a decisao no servidor.':'')))||'';if(errBack){mostrarErro(document.getElementById('pos_decisao_'+chave+suf), errBack);[].forEach.call(document.querySelectorAll('#pos_decisao_'+chave+suf+' ~ *'),function(){});btnsDec(chave,suf,false);return;}
if(registroIdx>-1){
DADOS[registroIdx].Campo33=decisao==='aprovado'?'Aprovado':'Reprovado';
DADOS[registroIdx].Campo42=decisor;
DADOS[registroIdx].Campo50=decisor;
}
var _msgTitulo=(decisao==='aprovado')?MSG_RC.aprovada:MSG_RC.reprovada;
var _msgTexto=_msgTitulo+(decisao==='reprovado'&&motivo?(' — motivo: '+motivo):'');
toastMsg(_msgTexto);
fecharModal();
var cardResultado=document.getElementById('resultado_'+chave);
if(cardResultado) cardResultado.remove();
renderTabela();
}catch(e){
mostrarErro(document.getElementById('pos_decisao_'+chave+suf), 'Erro ao enviar para o Maestro: '+e.message);
}
}
