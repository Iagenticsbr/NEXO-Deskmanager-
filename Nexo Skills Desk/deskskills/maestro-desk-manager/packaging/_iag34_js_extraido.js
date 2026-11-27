
var WEBHOOK = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8784.HO82uGCsE3WPlmIRloYjzDpfDZuiH7Ehq0cNZ6LtAQxTrkv5aVePJqxd4kBOACvF";
var D = {compradores: [], categorias: [], grupos: [], categorias_sem_comprador: []};
var ED_CATEGORIAS = [];
var ED_TIMES = [];
var ED_CHAVE_EXISTENTE = "";
function el(i){return document.getElementById(i)}
function esc(s){var d=document.createElement('div');d.textContent=(s==null?'':s);return d.innerHTML}
function toast(m,err){var t=el('toast');t.textContent=m;t.className=err?'err':'';t.style.display='block';clearTimeout(t._h);t._h=setTimeout(function(){t.style.display='none'},4200)}
function fechar(id){el(id).classList.remove('aberto')}
function abrir(id){el(id).classList.add('aberto')}
async function api(payload){var r=await fetch(WEBHOOK,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});var t=await r.text();try{return JSON.parse(t)}catch(e){return {ok:'N',erro:'Resposta inesperada',raw:t.slice(0,180)}}}
function marcarAtualizado(){var e=el('topbar_ts');if(!e)return;var d=new Date();var hh=String(d.getHours()).padStart(2,'0'),mm=String(d.getMinutes()).padStart(2,'0'),ss=String(d.getSeconds()).padStart(2,'0');e.textContent='Atualizado às '+hh+':'+mm+':'+ss;}
function tab(t){document.querySelectorAll('.tab').forEach(function(b){b.classList.toggle('ativa',b.dataset.tab===t)});['compradores','times','categorias','aprovacoes'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});if(t==='times')renderTimes();if(t==='categorias')renderCategorias();if(t==='aprovacoes')onEntrarAbaAprovacoes();}
async function boot(){el('lista_compradores').innerHTML='<div class="spin">Carregando…</div>';var d=await api({acao:'ListarCompradoresConfig'});if(d.ok!=='S'){el('lista_compradores').innerHTML='<div class="empty">Erro: '+esc(d.erro||'')+'</div>';return}
try{D.compradores=JSON.parse(d.compradores_json||'[]')}catch(e){D.compradores=[]}
try{D.categorias=JSON.parse(d.categorias_json||'[]')}catch(e){D.categorias=[]}
try{D.grupos=JSON.parse(d.grupos_json||'[]')}catch(e){D.grupos=[]}
try{D.categorias_sem_comprador=JSON.parse(d.categorias_sem_comprador_json||'[]')}catch(e){D.categorias_sem_comprador=[]}
renderAlerta();renderCompradores();marcarAtualizado();}
function renderAlerta(){var box=el('alerta_card');if(!D.categorias_sem_comprador.length){box.style.display='none';return}box.style.display='block';el('alerta_sem_comprador').innerHTML='<b>&#9888; Categorias sem comprador:</b> '+D.categorias_sem_comprador.map(esc).join(', ')+'. RCs nessas categorias vão para a fila do gestor de compras até alguém ser vinculado.';}
function renderCompradores(){if(!D.compradores.length){el('lista_compradores').innerHTML='<div class="empty">Nenhum comprador vinculado ainda.</div>';return}
el('lista_compradores').innerHTML=D.compradores.map(function(c){var cats=(c.categorias||[]).map(function(cc){return '<span class="chip'+(cc.padrao?' blue':'')+'">'+esc(cc.categoria)+(cc.padrao?' &middot; padrão':'')+'</span>'}).join(' ');var tms=(c.times||[]).map(function(t){return '<span class="chip">'+esc(t)+'</span>'}).join(' ');return '<div class="linha-c"><div class="info"><div class="nome">'+esc(c.nome)+'</div><div class="mail">'+esc(c.email)+'</div><div class="chips-wrap">'+(cats||'<span class="chip warn">Sem categoria</span>')+'</div><div class="chips-wrap" style="margin-top:4px">'+(tms||'')+'</div></div><button class="btn ghost mini" onclick="abrirEdicao(\''+esc(c.chave)+'\')">Editar</button></div>';}).join('');}
function renderTimes(){var porTime={};D.compradores.forEach(function(c){(c.times||[]).forEach(function(t){porTime[t]=porTime[t]||[];porTime[t].push(c.nome);});});var nomes=Object.keys(porTime).sort();if(!nomes.length){el('lista_times').innerHTML='<div class="empty">Nenhum time vinculado ainda.</div>';return}
el('lista_times').innerHTML=nomes.map(function(t){return '<div class="linha-c"><div class="info"><div class="nome">'+esc(t)+'</div><div class="chips-wrap">'+porTime[t].map(function(n){return '<span class="chip">'+esc(n)+'</span>'}).join('')+'</div></div></div>';}).join('');}
function renderCategorias(){var porCat={};D.compradores.forEach(function(c){(c.categorias||[]).forEach(function(cc){porCat[cc.categoria]=porCat[cc.categoria]||[];porCat[cc.categoria].push({nome:c.nome,padrao:cc.padrao});});});var nomes=Object.keys(porCat).sort();var semComprador=D.categorias_sem_comprador||[];var todas=Array.from(new Set(nomes.concat(semComprador))).sort();if(!todas.length){el('lista_categorias').innerHTML='<div class="empty">Nenhuma categoria encontrada ainda.</div>';return}
el('lista_categorias').innerHTML=todas.map(function(cat){var compradoresCat=porCat[cat]||[];var padrao=compradoresCat.find(function(x){return x.padrao});if(!compradoresCat.length)return '<div class="linha-c"><div class="info"><div class="nome">'+esc(cat)+'</div><span class="chip warn">Sem comprador vinculado</span></div></div>';return '<div class="linha-c"><div class="info"><div class="nome">'+esc(cat)+'</div><div class="chips-wrap">'+compradoresCat.map(function(x){return '<span class="chip'+(x.padrao?' blue':'')+'">'+esc(x.nome)+(x.padrao?' &middot; padrão':'')+'</span>'}).join('')+'</div></div></div>';}).join('');}
async function abrirEdicao(chave){ED_CHAVE_EXISTENTE=chave||'';el('ed_titulo').textContent=chave?'Editar comprador':'Adicionar comprador';el('btn_remover_comprador').style.display=chave?'inline-block':'none';
var dOps=await api({acao:'ListarOperadoresDisponiveis'});var ops=[];try{ops=JSON.parse(dOps.operadores_json||'[]')}catch(e){}
var sel=el('ed_operador');sel.innerHTML='<option value="">Selecione…</option>'+ops.map(function(o){return '<option value="'+esc(o.chave)+'" data-email="'+esc(o.email)+'" data-nome="'+esc(o.nome)+'">'+esc(o.nome)+'</option>'}).join('');
var existente=chave?D.compradores.find(function(c){return c.chave===chave}):null;
if(existente){sel.value=existente.chave_operador;el('ed_email').value=existente.email;ED_CATEGORIAS=JSON.parse(JSON.stringify(existente.categorias||[]));ED_TIMES=(existente.times||[]).slice();}
else{sel.value='';el('ed_email').value='';ED_CATEGORIAS=[];ED_TIMES=[];}
renderCategoriasEdicao();renderTimesEdicao();abrir('ov_edicao');}
function onOperadorChange(){var sel=el('ed_operador');var opt=sel.options[sel.selectedIndex];el('ed_email').value=opt?(opt.dataset.email||''):'';}
function renderCategoriasEdicao(){el('ed_categorias_lista').innerHTML=ED_CATEGORIAS.map(function(c,i){return '<div class="cat-pick"><input type="text" value="'+esc(c.categoria)+'" placeholder="Nome da categoria" onchange="ED_CATEGORIAS['+i+'].categoria=this.value"><label><input type="checkbox" '+(c.padrao?'checked':'')+' onchange="ED_CATEGORIAS['+i+'].padrao=this.checked"> Padrão</label><button type="button" class="btn ghost mini" onclick="removerCategoriaEdicao('+i+')">&times;</button></div>';}).join('')||'<p class="sub">Nenhuma categoria ainda.</p>';}
function addCategoriaEdicao(){ED_CATEGORIAS.push({categoria:'',padrao:false});renderCategoriasEdicao();}
function removerCategoriaEdicao(i){ED_CATEGORIAS.splice(i,1);renderCategoriasEdicao();}
function renderTimesEdicao(){el('ed_times_chips').innerHTML=ED_TIMES.map(function(t,i){return '<span class="chip blue">'+esc(t)+' <span style="cursor:pointer" onclick="removerTimeEdicao('+i+')">&times;</span></span>';}).join('')||'<span class="sub">Nenhum time ainda.</span>';}
function addTimeEdicao(){var v=(el('ed_time_custom').value||'').trim();if(!v)return;if(ED_TIMES.indexOf(v)===-1)ED_TIMES.push(v);el('ed_time_custom').value='';renderTimesEdicao();}
function removerTimeEdicao(i){ED_TIMES.splice(i,1);renderTimesEdicao();}
async function salvarComprador(){var sel=el('ed_operador');var opt=sel.options[sel.selectedIndex];if(!sel.value){toast('Selecione um operador.',true);return}
var categoriasValidas=ED_CATEGORIAS.filter(function(c){return c.categoria&&c.categoria.trim()});
var r=await api({acao:'SalvarComprador',chave_operador:sel.value,nome:opt.dataset.nome,email:opt.dataset.email,categorias:categoriasValidas,times:ED_TIMES});
if(r.ok==='S'){toast('Comprador salvo.');fechar('ov_edicao');boot()}else{toast('Falha: '+esc(r.erro||''),true)}}
async function removerComprador(){if(!ED_CHAVE_EXISTENTE)return;if(!confirm('Remover este comprador da central de controle?'))return;var r=await api({acao:'RemoverComprador',chave:ED_CHAVE_EXISTENTE});if(r.ok==='S'){toast('Comprador removido.');fechar('ov_edicao');boot()}else{toast('Falha: '+esc(r.erro||''),true)}}

var AP_PENDENTES=[],AP_EQUIPE=[];
function onEntrarAbaAprovacoes(){
var sel=el('ap_nome_aprovador');
if(sel && !sel.value && localStorage.getItem('nx_nome_aprovador')) sel.value=localStorage.getItem('nx_nome_aprovador');
if(sel && sel.value) carregarPendenciasAprovador();
}
function renderPendentesAprovacao(){
var box=el('ap_lista_pendentes');
if(!AP_PENDENTES.length){box.innerHTML='<div class="empty">Nenhuma RC pendente de aprovação.</div>';return}
box.innerHTML=AP_PENDENTES.map(function(p,i){
return '<div class="linha-c"><div class="info"><div class="nome">'+esc(p.rc)+' — '+esc(p.item)+'</div>'+
'<div class="mail">Solicitante: '+esc(p.solicitante)+' · Centro de custo: '+esc(p.centro_custo)+' · Data: '+esc(p.data_solicitacao)+'</div>'+
'<div class="chip blue" style="margin-top:4px">R$ '+esc(p.valor)+'</div></div>'+
'<div style="display:flex;gap:6px;flex-wrap:wrap">'+
'<button class="btn ok mini" onclick="aprovarRC('+i+')">Aprovar</button>'+
'<button class="btn danger mini" onclick="abrirReprovar('+i+')">Reprovar</button>'+
'<button class="btn ghost mini" onclick="abrirDelegar('+i+')">Delegar</button>'+
'</div></div>'+
'<div id="ap_reprovar_'+i+'" style="display:none;padding:10px 0"><input type="text" id="ap_motivo_'+i+'" placeholder="Motivo da reprovação (obrigatório)" style="margin-bottom:6px"><button class="btn danger mini" onclick="reprovarRC('+i+')">Confirmar reprovação</button></div>'+
'<div id="ap_delegar_'+i+'" style="display:none;padding:10px 0"><input type="text" id="ap_delegado_'+i+'" placeholder="Nome de quem vai receber a aprovação"><button class="btn ghost mini" style="margin-top:6px" onclick="delegarRC('+i+')">Confirmar delegação</button></div>';
}).join('');
}
function renderEquipeAprovacao(){
var box=el('ap_lista_equipe');
if(!AP_EQUIPE.length){box.innerHTML='<div class="empty">Nenhuma RC da equipe.</div>';return}
box.innerHTML=AP_EQUIPE.map(function(p){return '<div class="linha-c"><div class="info"><div class="nome">'+esc(p.rc)+' — '+esc(p.item)+'</div><div class="mail">Solicitante: '+esc(p.solicitante)+' · Aprovador: '+esc(p.aprovador_efetivo)+'</div></div></div>';}).join('');
}
async function carregarPendenciasAprovador(){
var nome=(el('ap_nome_aprovador').value||'').trim();
if(!nome)return;
localStorage.setItem('nx_nome_aprovador',nome);
var d=await api({acao:'ListarPendenciasAprovadorIndicado',nome_aprovador:nome});
if(d.ok!=='S'){toast('Falha: '+esc(d.erro||''),true);return}
try{AP_PENDENTES=JSON.parse(d.pendentes_json||'[]')}catch(e){AP_PENDENTES=[]}
try{AP_EQUIPE=JSON.parse(d.equipe_json||'[]')}catch(e){AP_EQUIPE=[]}
renderPendentesAprovacao();renderEquipeAprovacao();
}
async function aprovarRC(i){
var p=AP_PENDENTES[i];var nome=(el('ap_nome_aprovador').value||'').trim();
var r=await api({acao:'AprovarRCIndicada',rc_pacote:p.pacote,aprovador:nome});
if(r.ok==='S'){toast('RC aprovada.');carregarPendenciasAprovador()}else{toast('Falha: '+esc(r.erro||''),true)}
}
function abrirReprovar(i){el('ap_reprovar_'+i).style.display='block'}
async function reprovarRC(i){
var p=AP_PENDENTES[i];var nome=(el('ap_nome_aprovador').value||'').trim();
var motivo=(el('ap_motivo_'+i).value||'').trim();
if(!motivo){toast('Informe o motivo da reprovação.',true);return}
var r=await api({acao:'ReprovarRCIndicada',rc_pacote:p.pacote,aprovador:nome,motivo:motivo});
if(r.ok==='S'){toast('RC reprovada.');carregarPendenciasAprovador()}else{toast('Falha: '+esc(r.erro||''),true)}
}
function abrirDelegar(i){el('ap_delegar_'+i).style.display='block'}
async function delegarRC(i){
var p=AP_PENDENTES[i];var nome=(el('ap_nome_aprovador').value||'').trim();
var delegado=(el('ap_delegado_'+i).value||'').trim();
if(!delegado){toast('Informe para quem delegar.',true);return}
var r=await api({acao:'DelegarAprovacaoIndicada',rc_pacote:p.pacote,aprovador_original:nome,delegado_para:delegado});
if(r.ok==='S'){toast('Aprovação delegada para '+esc(delegado)+'.');carregarPendenciasAprovador()}else{toast('Falha: '+esc(r.erro||''),true)}
}
document.addEventListener('keydown',function(e){if(e.key==='Escape')fechar('ov_edicao')});
boot();
