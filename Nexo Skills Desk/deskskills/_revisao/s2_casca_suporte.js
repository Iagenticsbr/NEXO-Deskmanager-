/* ---- S2 suporte: botao ao lado da logo + chamados do usuario ---- */
var SUP={url:'__SUP_AGENTE_URL__',ov:null,foco:null,inertes:[],aba:'novo',ocup:false,cod:''};
var SUP_TIPOS=[['bug','Algo não funciona','Erro, tela travada ou resultado errado'],['duvida','Dúvida','Como fazer algo no Nexo'],['configuracao','Configuração','Regras, alçadas, e-mail, cadastros'],['acesso','Acesso','Perfil, permissão ou tela que não aparece'],['melhoria','Sugestão de melhoria','Ideia para o Nexo']];
var SUP_ETAPA={novo:'Recebido',diagnostico:'Em análise',triagem:'Em análise',correcao:'Em correção',aprovacao:'Em correção',validacao:'Aguardando você',resolvido:'Resolvido',cancelado:'Cancelado'};
function supInit(){var b=document.getElementById('bsup');if(!b)return;if(!NX||!NX.ctx||SUP.url.indexOf('https://')!==0){b.hidden=true;return}b.addEventListener('click',function(){supAbrir('novo')})}
function supTela(){var it=(typeof cur!=='undefined'&&cur&&cur!=='home')?achar(cur):null;var f=it?(it.f||it.id):'home';var u=(NX.frames||{})[f]||'';var m=/token=[^.]+\.(\d+)\./.exec(u);return {tela:f,tela_nome:it?it.t:'Início',maestro:m?m[1]:''}}
function supPost(p){return post(SUP.url,p).then(function(d){if(d&&d.resultado&&!d.ok)d=d.resultado;return d})}
function supData(s){s=String(s||'');var m=/^(\d{4})-(\d{2})-(\d{2})[ T]?(\d{2}:\d{2})?/.exec(s);return m?(m[3]+'/'+m[2]+'/'+m[1]+(m[4]?' '+m[4]:'')):s}
function supMsg(t,cls){var e=SUP.ov&&SUP.ov.querySelector('#sup_m');if(!e)return;e.className='sup-m '+(cls||'');e.textContent=t||'';e.hidden=!t}
function supCorpoNovo(){var tl=supTela();var h='<form id="sup_f" novalidate><fieldset><legend>O que você precisa?</legend><div class="sup-tp">';
SUP_TIPOS.forEach(function(t,i){h+='<label class="sup-op"><input type="radio" name="sup_tipo" value="'+t[0]+'"'+(i===0?' checked':'')+'><span><b>'+esc(t[1])+'</b><small>'+esc(t[2])+'</small></span></label>'});
h+='</div></fieldset><div class="sup-g"><div><label for="sup_ti">Título</label><input id="sup_ti" maxlength="120" autocomplete="off" placeholder="Ex.: não consigo enviar a RC para aprovação" required aria-required="true"></div>'+
'<div><label for="sup_ur">Urgência</label><select id="sup_ur"><option value="baixa">Baixa: posso esperar</option><option value="media" selected>Média: atrapalha o trabalho</option><option value="alta">Alta: estou parado</option><option value="critica">Crítica: ninguém consegue usar</option></select></div></div>'+
'<label for="sup_de">Descreva o que aconteceu</label><textarea id="sup_de" maxlength="4000" required aria-required="true" aria-describedby="sup_dica" placeholder="O que você estava fazendo, o que esperava e o que apareceu (copie a mensagem de erro, se houver)."></textarea>'+
'<p class="sup-dica" id="sup_dica">Vamos anexar automaticamente o ambiente, a tela atual (<b>'+esc(tl.tela_nome)+'</b>), o seu usuário e o horário. Nosso agente analisa o ambiente e você recebe as atualizações por e-mail.</p></form>';
return h}
function supAbrir(aba){if(SUP.ov){supAba(aba);return}SUP.foco=document.activeElement;
var ov=document.createElement('div');ov.className='sup-ov';ov.id='sup';
ov.innerHTML='<section class="sup" role="dialog" aria-modal="true" aria-labelledby="sup_t"><div class="sup-h"><div><h2 id="sup_t" tabindex="-1">Suporte do Nexo</h2><p>Abra um chamado ou acompanhe os seus.</p></div><span class="sp"></span><button type="button" class="ib" id="sup_x" aria-label="Fechar o suporte">'+svg('x',16)+'</button></div>'+
'<div class="sup-tabs" role="tablist" aria-label="Suporte"><button type="button" role="tab" id="sup_tn" aria-controls="sup_b">Abrir chamado</button><button type="button" role="tab" id="sup_tm" aria-controls="sup_b">Meus chamados</button></div>'+
'<p class="sup-m" id="sup_m" role="alert" hidden></p><div class="sup-b" id="sup_b" role="tabpanel" tabindex="-1"></div><div class="sup-f" id="sup_ft"></div></section>';
Array.prototype.forEach.call(document.body.children,function(c){if(c!==ov&&!c.hasAttribute('inert')&&c.tagName!=='SCRIPT'){c.setAttribute('inert','');c.setAttribute('aria-hidden','true');SUP.inertes.push(c)}});
document.body.appendChild(ov);SUP.ov=ov;
ov.querySelector('#sup_x').addEventListener('click',supFechar);ov.querySelector('#sup_tn').addEventListener('click',function(){supAba('novo')});ov.querySelector('#sup_tm').addEventListener('click',function(){supAba('meus')});
document.addEventListener('keydown',supTecla);ov.addEventListener('mousedown',function(e){if(e.target===ov)supFechar()});
supAba(aba||'novo');ov.querySelector('#sup_t').focus()}
function supAba(a){SUP.aba=a;var ov=SUP.ov;supMsg('');ov.querySelector('#sup_tn').setAttribute('aria-selected',a==='novo'?'true':'false');ov.querySelector('#sup_tm').setAttribute('aria-selected',a!=='novo'?'true':'false');
var b=ov.querySelector('#sup_b'),f=ov.querySelector('#sup_ft');
if(a==='novo'){b.innerHTML=supCorpoNovo();f.innerHTML='<span class="sp"></span><button type="button" class="sup-btn" id="sup_c">Cancelar</button><button type="button" class="sup-btn pri" id="sup_e">Enviar chamado</button>';
f.querySelector('#sup_c').addEventListener('click',supFechar);f.querySelector('#sup_e').addEventListener('click',supEnviar);b.querySelector('#sup_f').addEventListener('submit',function(e){e.preventDefault();supEnviar()})}
else if(a==='meus'){f.innerHTML='<span class="sp"></span><button type="button" class="sup-btn" id="sup_at">Atualizar</button>';f.querySelector('#sup_at').addEventListener('click',function(){supAba('meus')});supMeus()}
else supVer(SUP.cod);if(!ov.contains(document.activeElement))b.focus()}
function supEnviar(){if(SUP.ocup)return;var ov=SUP.ov,tp=ov.querySelector('input[name="sup_tipo"]:checked'),ti=ov.querySelector('#sup_ti'),de=ov.querySelector('#sup_de');
if(!ti.value.trim()||ti.value.trim().length<5){supMsg('Escreva um título com pelo menos 5 caracteres.','er');ti.setAttribute('aria-invalid','true');ti.focus();return}ti.removeAttribute('aria-invalid');
if(de.value.trim().length<10){supMsg('Descreva o que aconteceu (pelo menos 10 caracteres).','er');de.setAttribute('aria-invalid','true');de.focus();return}de.removeAttribute('aria-invalid');
var tl=supTela(),bt=ov.querySelector('#sup_e');SUP.ocup=true;bt.disabled=true;bt.textContent='Enviando…';supMsg('Abrindo o chamado…','');
supPost({sup:'abrir',tipo:tp?tp.value:'bug',urgencia:ov.querySelector('#sup_ur').value,titulo:ti.value.trim(),descricao:de.value.trim(),tela:tl.tela,tela_nome:tl.tela_nome,maestro:tl.maestro,navegador:navigator.userAgent.slice(0,160),tamanho:innerWidth+'x'+innerHeight}).then(function(d){SUP.ocup=false;
if(!d||d.ok!=='S'){bt.disabled=false;bt.textContent='Enviar chamado';supMsg((d&&d.erro)||'Não foi possível abrir o chamado agora. Tente de novo.','er');return}
SUP.cod=d.cod;ov.querySelector('#sup_b').innerHTML='<div class="sup-ok" role="status"><b>Chamado '+esc(d.cod)+' aberto</b><span>Prioridade '+esc(d.prioridade)+'. Você vai receber as atualizações por e-mail'+(d.email?' ('+esc(d.email)+')':'')+'.'+(d.diagnostico_automatico==='S'?' Nosso agente já está analisando o ambiente.':'')+'</span></div>';supMsg('');
ov.querySelector('#sup_ft').innerHTML='<button type="button" class="sup-btn" id="sup_vm">Ver meus chamados</button><span class="sp"></span><button type="button" class="sup-btn pri" id="sup_ok">Fechar</button>';
ov.querySelector('#sup_vm').addEventListener('click',function(){supAba('meus')});ov.querySelector('#sup_ok').addEventListener('click',supFechar);ov.querySelector('#sup_ok').focus()})
.catch(function(){SUP.ocup=false;bt.disabled=false;bt.textContent='Enviar chamado';supMsg('Sem resposta do servidor. Verifique a conexão e tente de novo.','er')})}
function supMeus(){var b=SUP.ov.querySelector('#sup_b');b.innerHTML='<p class="sup-dica" role="status">Carregando os seus chamados…</p>';
supPost({sup:'meus'}).then(function(d){if(!SUP.ov||SUP.aba!=='meus')return;if(!d||d.ok!=='S'){b.innerHTML='';supMsg((d&&d.erro)||'Não foi possível carregar os chamados.','er');return}
var L=d.tickets||[];b.innerHTML=L.length?'<ul class="sup-l">'+L.map(function(t){return '<li><button type="button" class="sup-it" data-cod="'+esc(t.cod)+'"><span class="sup-st '+esc(t.etapa)+'">'+esc(SUP_ETAPA[t.etapa]||t.etapa_nome)+'</span><b>'+esc(t.titulo)+'</b><small>'+esc(t.cod)+' · '+esc(t.tipo_nome)+' · aberto em '+esc(supData(t.criado))+'</small></button></li>'}).join('')+'</ul>':'<p class="sup-dica">Você ainda não abriu chamados por aqui.</p>';
Array.prototype.forEach.call(b.querySelectorAll('.sup-it'),function(x){x.addEventListener('click',function(){SUP.cod=x.getAttribute('data-cod');supAba('ver')})})}).catch(function(){supMsg('Sem resposta do servidor.','er')})}
function supVer(cod){var b=SUP.ov.querySelector('#sup_b'),f=SUP.ov.querySelector('#sup_ft');b.innerHTML='<p class="sup-dica" role="status">Carregando o chamado '+esc(cod)+'…</p>';
f.innerHTML='<button type="button" class="sup-btn" id="sup_vt">Voltar</button><span class="sp"></span>';f.querySelector('#sup_vt').addEventListener('click',function(){supAba('meus')});
supPost({sup:'ver',cod:cod}).then(function(d){if(!SUP.ov||SUP.aba!=='ver')return;if(!d||d.ok!=='S'){b.innerHTML='';supMsg((d&&d.erro)||'Não foi possível abrir o chamado.','er');return}
var t=d.ticket,fim=t.etapa==='resolvido'||t.etapa==='cancelado';
b.innerHTML='<div class="sup-cab"><span class="sup-st '+esc(t.etapa)+'">'+esc(SUP_ETAPA[t.etapa]||t.etapa_nome)+'</span><h3>'+esc(t.titulo)+'</h3><small>'+esc(t.cod)+' · '+esc(t.tipo_nome)+' · prioridade '+esc(t.prioridade)+' · aberto em '+esc(supData(t.criado))+'</small></div>'+
'<ol class="sup-h2" aria-label="Histórico do chamado">'+(d.historico||[]).map(function(h){return '<li class="'+(h.origem==='cliente'?'cli':'')+'"><small>'+esc(supData(h.quando))+' · '+esc(h.quem||'Suporte')+(h.status?' · '+esc(h.status):'')+'</small><p>'+esc(h.texto).replace(/\n/g,'<br>')+'</p></li>'}).join('')+'</ol>'+
'<label for="sup_rp">'+(fim?'Ainda com problema? Responda para reabrir':'Responder ao suporte')+'</label><textarea id="sup_rp" maxlength="4000" placeholder="Escreva a sua mensagem."></textarea>';
f.insertAdjacentHTML('beforeend','<button type="button" class="sup-btn pri" id="sup_ev">'+(fim?'Reabrir e enviar':'Enviar resposta')+'</button>');
f.querySelector('#sup_ev').addEventListener('click',function(){var tx=SUP.ov.querySelector('#sup_rp'),bt=this;if(tx.value.trim().length<2){supMsg('Escreva a sua mensagem.','er');tx.focus();return}bt.disabled=true;
supPost({sup:'responder',cod:cod,texto:tx.value.trim()}).then(function(r){bt.disabled=false;if(!r||r.ok!=='S'){supMsg((r&&r.erro)||'Não foi possível enviar.','er');return}supAba('ver');supMsg('Mensagem enviada.','ok')}).catch(function(){bt.disabled=false;supMsg('Sem resposta do servidor.','er')})})}).catch(function(){supMsg('Sem resposta do servidor.','er')})}
function supTecla(e){if(!SUP.ov)return;if(e.key==='Escape'){e.preventDefault();supFechar();return}if(e.key!=='Tab')return;
var vis=Array.prototype.filter.call(SUP.ov.querySelectorAll('button,textarea,input,select'),function(x){return !x.disabled&&!x.hidden&&x.offsetParent!==null&&(x.type!=='radio'||x.checked)});if(!vis.length)return;
var a=vis[0],z=vis[vis.length-1];if(e.shiftKey&&(document.activeElement===a||document.activeElement===SUP.ov.querySelector('#sup_t'))){e.preventDefault();z.focus()}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus()}}
function supFechar(){if(!SUP.ov||SUP.ocup)return;document.removeEventListener('keydown',supTecla);SUP.ov.remove();SUP.ov=null;SUP.inertes.forEach(function(c){c.removeAttribute('inert');c.removeAttribute('aria-hidden')});SUP.inertes=[];try{if(SUP.foco&&SUP.foco.focus)SUP.foco.focus()}catch(e){}}
