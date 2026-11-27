/* ---- R28 pesquisa de satisfacao (popup ao entrar no Nexo) ---- */
var PQ={d:null,p:1,r:{modulos:{}},ov:null,foco:null,ocup:false,inertes:[]};
var PQ_ESC={geral:['Muito insatisfeito','Insatisfeito','Neutro','Satisfeito','Muito satisfeito'],navegacao:['Muito difícil','Difícil','Razoável','Fácil','Muito fácil'],velocidade:['Muito lenta','Lenta','Razoável','Rápida','Muito rápida']};
var PQ_PASSOS=['Visão geral','Por módulo','Recomendação e comentário'];
function pqInit(){if(!NX||!NX.frames||!NX.frames.mia||!NX.ctx)return;
try{if(navigator.webdriver)return}catch(e){} /* navegador automatizado (regressao) nao recebe a pesquisa */
setTimeout(function(){post(NX.frames.mia,{acao:'PesquisaSatisfacao',op:'estado'}).then(function(d){if(!d||d.ok!=='S')return;var e={};try{e=JSON.parse(d.pesquisa_json||'{}')}catch(x){return}
if(e.mostrar==='S'){PQ.d=e;pqAbrir()}}).catch(function(){})},1800)}
function pqEscala(nome,leg,rot){var h='<fieldset><legend>'+leg+'</legend><div class="pq-esc l5">';
for(var i=1;i<=5;i++){h+='<label class="pq-op"><input type="radio" name="pq_'+nome+'" value="'+i+'"'+(String(PQ.r[nome])===String(i)?' checked':'')+' aria-label="'+i+' de 5, '+rot[i-1]+'"><span>'+i+'<small>'+rot[i-1]+'</small></span></label>'}
return h+'</div><div class="pq-ex" aria-hidden="true"><span>1 = '+rot[0].toLowerCase()+'</span><span>5 = '+rot[4].toLowerCase()+'</span></div></fieldset>'}
function pqCorpo(){var h='<p class="pq-er" id="pq_er" role="alert" hidden></p>';
if(PQ.p===1){h+=pqEscala('geral','De modo geral, qual é o seu nível de satisfação com o Nexo?',PQ_ESC.geral)+pqEscala('navegacao','Como está a sua navegação? (encontrar telas, menus e o que precisa)',PQ_ESC.navegacao)+pqEscala('velocidade','E a velocidade? (telas carregando e respostas da MIA)',PQ_ESC.velocidade)}
else if(PQ.p===2){h+='<p style="margin:0 0 12px;color:var(--muted);font-size:14px">Dê uma nota de 1 (muito ruim) a 5 (excelente) para cada módulo que você usa. Se não usa, marque “Não uso”.</p>';
(PQ.d.modulos||[]).forEach(function(m){var v=PQ.r.modulos[m.id];h+='<fieldset class="pq-mod"><legend>'+esc(m.nome)+'</legend><div class="pq-esc">';
for(var i=1;i<=5;i++){h+='<label class="pq-op"><input type="radio" name="pqm_'+esc(m.id)+'" data-mod="'+esc(m.id)+'" value="'+i+'"'+(String(v)===String(i)?' checked':'')+' aria-label="'+esc(m.nome)+': nota '+i+' de 5"><span>'+i+'</span></label>'}
h+='<label class="pq-op nu"><input type="radio" name="pqm_'+esc(m.id)+'" data-mod="'+esc(m.id)+'" value="0"'+(String(v)==='0'?' checked':'')+' aria-label="'+esc(m.nome)+': não uso"><span>Não uso</span></label></div></fieldset>'})}
else{h+='<fieldset><legend>Em uma escala de 0 a 10, quanto você recomendaria o Nexo a um colega?</legend><div class="pq-esc l11">';
for(var n=0;n<=10;n++){h+='<label class="pq-op"><input type="radio" name="pq_nps" value="'+n+'"'+(String(PQ.r.nps)===String(n)?' checked':'')+' aria-label="'+n+' de 10"><span>'+n+'</span></label>'}
h+='</div><div class="pq-ex" aria-hidden="true"><span>0 = de jeito nenhum</span><span>10 = com certeza</span></div></fieldset>';
h+='<label class="pq-lb" for="pq_com">O que podemos melhorar? (opcional)</label><textarea id="pq_com" maxlength="1000" placeholder="Conte o que atrapalha, o que falta ou o que você mais gosta.">'+esc(PQ.r.comentario||'')+'</textarea>'}
return h}
function pqRender(){var ov=PQ.ov;ov.querySelector('#pq_passo').textContent='Passo '+PQ.p+' de 3 \u00b7 '+PQ_PASSOS[PQ.p-1];ov.querySelector('.pq-pr>i').style.width=(PQ.p*100/3)+'%';
ov.querySelector('.pq-b').innerHTML=pqCorpo();ov.querySelector('.pq-b').scrollTop=0;
var vt=ov.querySelector('#pq_vt');vt.hidden=PQ.p===1;var nx=ov.querySelector('#pq_nx');nx.textContent=PQ.p===3?'Enviar respostas':'Próximo';nx.disabled=false}
function pqErro(t,foco){var e=PQ.ov.querySelector('#pq_er');if(!e)return;e.textContent=t;e.hidden=!t;if(foco){var f=PQ.ov.querySelector(foco);if(f)f.focus()}}
function pqLer(ev){var t=ev.target;if(!t)return;if(t.type==='radio'){if(t.getAttribute('data-mod'))PQ.r.modulos[t.getAttribute('data-mod')]=+t.value;else PQ.r[t.name.replace('pq_','')]=+t.value;pqErro('')}else if(t.id==='pq_com')PQ.r.comentario=t.value}
function pqProximo(){if(PQ.ocup)return;if(PQ.p===1){var falta=PQ.r.geral?(PQ.r.navegacao?'':'navegacao'):'geral';if(falta){pqErro('Escolha uma nota para a satisfação geral e para a navegação.','input[name="pq_'+falta+'"]');return}}
if(PQ.p<3){PQ.p++;pqRender();PQ.ov.querySelector('#pq_t').focus();return}pqEnviar()}
function pqVoltar(){if(PQ.p>1&&!PQ.ocup){PQ.p--;pqRender();PQ.ov.querySelector('#pq_t').focus()}}
function pqEnviar(){var nx=PQ.ov.querySelector('#pq_nx');PQ.ocup=true;nx.disabled=true;nx.textContent='Enviando…';
post(NX.frames.mia,{acao:'PesquisaSatisfacao',op:'responder',respostas:PQ.r}).then(function(d){PQ.ocup=false;if(!d||d.ok!=='S'){nx.disabled=false;nx.textContent='Enviar respostas';pqErro((d&&d.erro)||'Não foi possível enviar agora. Tente de novo.');return}pqFim('Obrigado pela sua resposta!','Ela ajuda a melhorar cada módulo do Nexo.')})
.catch(function(){PQ.ocup=false;nx.disabled=false;nx.textContent='Enviar respostas';pqErro('Não foi possível enviar agora. Verifique a conexão e tente de novo.')})}
function pqFim(t,s){var ov=PQ.ov;ov.querySelector('.pq-pr>i').style.width='100%';ov.querySelector('#pq_passo').textContent='Pesquisa concluída';
ov.querySelector('.pq-b').innerHTML='<div class="pq-ok" role="status"><b>'+esc(t)+'</b><span>'+esc(s)+'</span></div>';
ov.querySelector('.pq-f').innerHTML='<span class="sp"></span><button type="button" class="pq-btn pri" id="pq_fc">Fechar</button>';ov.querySelector('#pq_fc').addEventListener('click',pqFechar);ov.querySelector('#pq_fc').focus()}
function pqAdiar(){if(PQ.ocup)return;post(NX.frames.mia,{acao:'PesquisaSatisfacao',op:'adiar',tela:cur||''}).catch(function(){});pqFechar()}
function pqNunca(){if(PQ.ocup)return;PQ.ocup=true;post(NX.frames.mia,{acao:'PesquisaSatisfacao',op:'dispensar',tela:cur||''}).then(function(d){PQ.ocup=false;if(!d||d.ok!=='S'){pqErro((d&&d.erro)||'Não foi possível salvar a sua escolha agora.');return}pqFim('Tudo certo.','Esta pesquisa não será mostrada novamente para você.')}).catch(function(){PQ.ocup=false;pqErro('Não foi possível salvar a sua escolha agora.')})}
function pqTecla(e){if(e.key==='Escape'){e.preventDefault();if(PQ.ov.querySelector('#pq_fc'))pqFechar();else pqAdiar();return}
if(e.key!=='Tab')return;var fs=Array.prototype.filter.call(PQ.ov.querySelectorAll('button,textarea,input'),function(x){return !x.disabled&&!x.hidden&&x.offsetParent!==null&&(x.type!=='radio'||x.checked||!PQ.ov.querySelector('input[name="'+x.name+'"]:checked'))});
var vis=[],vistos={};fs.forEach(function(x){if(x.type==='radio'){if(vistos[x.name])return;vistos[x.name]=1}vis.push(x)});if(!vis.length)return;
var a=vis[0],z=vis[vis.length-1];if(e.shiftKey&&(document.activeElement===a||document.activeElement===PQ.ov.querySelector('#pq_t'))){e.preventDefault();z.focus()}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus()}}
function pqAbrir(){if(PQ.ov)return;PQ.foco=document.activeElement;PQ.p=1;
var ov=document.createElement('div');ov.className='pq-ov';ov.id='pq';
ov.innerHTML='<section class="pq" role="dialog" aria-modal="true" aria-labelledby="pq_t" aria-describedby="pq_d"><div class="pq-h"><span class="orb">'+svg('spark',20)+'</span><div><h2 id="pq_t" tabindex="-1">'+(PQ.d.nome?esc(PQ.d.nome)+', como está':'Como está')+' a sua experiência no Nexo?</h2><p id="pq_d">Pesquisa rápida (cerca de 1 minuto). Suas respostas ajudam a melhorar cada módulo. <span id="pq_passo" aria-live="polite"></span></p></div><span class="sp"></span><button type="button" class="ib" id="pq_x" aria-label="Fechar e responder depois">'+svg('x',16)+'</button></div>'+
'<div class="pq-pr" aria-hidden="true"><i style="width:33%"></i></div><div class="pq-b"></div>'+
'<div class="pq-f"><button type="button" class="pq-lnk" id="pq_nn">Não mostrar novamente</button><span class="sp"></span><button type="button" class="pq-btn" id="pq_ag">Agora não</button><button type="button" class="pq-btn" id="pq_vt">Voltar</button><button type="button" class="pq-btn pri" id="pq_nx">Próximo</button></div></section>';
Array.prototype.forEach.call(document.body.children,function(c){if(c!==ov&&!c.hasAttribute('inert')&&c.tagName!=='SCRIPT'){c.setAttribute('inert','');c.setAttribute('aria-hidden','true');PQ.inertes.push(c)}});
document.body.appendChild(ov);PQ.ov=ov;
ov.querySelector('.pq-b').addEventListener('change',pqLer);ov.querySelector('.pq-b').addEventListener('input',pqLer);ov.addEventListener('keydown',pqTecla);
ov.querySelector('#pq_x').addEventListener('click',pqAdiar);ov.querySelector('#pq_ag').addEventListener('click',pqAdiar);ov.querySelector('#pq_nn').addEventListener('click',pqNunca);
ov.querySelector('#pq_vt').addEventListener('click',pqVoltar);ov.querySelector('#pq_nx').addEventListener('click',pqProximo);
pqRender();ov.querySelector('#pq_t').focus()}
function pqFechar(){if(!PQ.ov)return;PQ.ov.remove();PQ.ov=null;PQ.inertes.forEach(function(c){c.removeAttribute('inert');c.removeAttribute('aria-hidden')});PQ.inertes=[];try{if(PQ.foco&&PQ.foco.focus)PQ.foco.focus()}catch(e){}}
