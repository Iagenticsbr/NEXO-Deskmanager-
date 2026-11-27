import patches

HTML_TAB_BTN = '<button class="tab" data-tab="acessos" onclick="tab(\'acessos\')">Acessos</button>'

HTML_SECTION = '''<div id="tb_acessos" style="display:none">
<h2>Acessos ao Nexo</h2>
<p class="sub">Todo usuário cadastrado como solicitante já abre requisições e acompanha as suas. Aqui você libera os demais perfis: <b>Gestor</b> aprova as RCs da equipe, <b>Comprador</b> aprova alçadas, negocia cotações e vê o spend, e <b>Torre de Controle</b> (master) configura tudo e libera acessos. Cada pessoa só vê as telas do seu perfil.</p>
<div class="frm2">
<div><label for="ac_operador">Pessoa</label><select id="ac_operador"></select></div>
<div><label>Perfis liberados</label>
<label class="chk"><input type="checkbox" id="ac_gestor"> Gestor</label>
<label class="chk"><input type="checkbox" id="ac_comprador"> Comprador</label>
<label class="chk"><input type="checkbox" id="ac_master"> Torre de Controle (master)</label></div>
</div>
<div class="acao-bar"><button class="btn" onclick="salvarAcesso()">Liberar acesso</button></div>
<h2 style="margin-top:22px;font-size:14px">Quem tem acesso hoje</h2>
<div id="lista_acessos"></div>
</div>'''

CSS = ".chk{display:flex;gap:8px;align-items:center;margin:6px 0;font-weight:500;color:var(--escuro)}.chk input{width:auto}@media(max-width:720px){.frm2{grid-template-columns:1fr}.topbar{padding:10px 14px}.wrap{padding:0 12px;margin:14px auto}.card{padding:16px}.tabs{overflow-x:auto}.tab{white-space:nowrap}}"

JS = r'''
var NXC=window.NX_CTX||null,NXV=window.NX_VIEW||'';
var PERFIS=[],OPS=[];
var PF_NOME={master:'Torre de Controle',comprador:'Comprador',gestor:'Gestor'};
async function renderAcessos(){
var box=el('lista_acessos');box.innerHTML='<div class="spin">Carregando…</div>';
var r=await api({acao:'ListarPerfis'});
if(r.ok!=='S'){box.innerHTML='<div class="empty">Erro: '+esc(r.erro||'')+'</div>';return}
try{PERFIS=JSON.parse(r.perfis_json||'[]')}catch(e){PERFIS=[]}
if(!OPS.length){var o=await api({acao:'ListarOperadoresDisponiveis'});try{OPS=JSON.parse(o.operadores_json||'[]')}catch(e){OPS=[]}
el('ac_operador').innerHTML='<option value="">Selecione…</option>'+OPS.map(function(x){return '<option value="'+esc(String(x.email).toLowerCase())+'">'+esc(x.nome)+' — '+esc(x.email)+'</option>'}).join('')}
var at=PERFIS.filter(function(p){return p.ativo&&p.perfis.length});
box.innerHTML=at.length?at.map(function(p){var ch=p.perfis.map(function(x){return '<span class="chip '+(x==='master'?'warn':'blue')+'">'+esc(PF_NOME[x]||x)+'</span>'}).join(' ');
return '<div class="linha-c"><div class="info"><div class="nome">'+esc(p.nome||p.email)+'</div><div class="mail">'+esc(p.email)+'</div></div><div>'+ch+'</div>'+
'<button class="btn ghost mini" data-em="'+esc(p.email)+'" onclick="editarAcesso(this.dataset.em)">Editar</button>'+
'<button class="btn danger mini" data-em="'+esc(p.email)+'" onclick="revogarAcesso(this.dataset.em)">Revogar</button></div>'}).join(''):'<div class="empty">Ninguém com perfil liberado ainda.</div>';
}
function editarAcesso(em){var p=PERFIS.filter(function(x){return x.email===em})[0];if(!p)return;el('ac_operador').value=em;['gestor','comprador','master'].forEach(function(k){el('ac_'+k).checked=p.perfis.indexOf(k)>-1});window.scrollTo(0,0)}
async function gravarAcesso(em,perfis,ativo){
var op=OPS.filter(function(x){return String(x.email).toLowerCase()===em})[0]||{};
var p=PERFIS.filter(function(x){return x.email===em})[0]||{};
var r=await api({acao:'SalvarPerfil',email:em,nome:op.nome||p.nome||'',chave_operador:op.chave||p.chave_operador||'',perfis:perfis,ativo:ativo,por:(NXC&&NXC.nome)||'master'});
if(r.ok==='S'){toast(ativo==='N'?'Acesso revogado.':'Acesso liberado.');renderAcessos()}else{toast(r.erro||'Falha ao salvar o acesso.',true)}
}
function salvarAcesso(){var em=el('ac_operador').value;if(!em){toast('Selecione a pessoa.',true);return}
var pf=['gestor','comprador','master'].filter(function(k){return el('ac_'+k).checked});
if(!pf.length){toast('Marque ao menos um perfil (ou use Revogar).',true);return}gravarAcesso(em,pf,'S')}
function revogarAcesso(em){gravarAcesso(em,[],'N')}
function aplicarView(){
var hide=function(t){var b=document.querySelector('.tab[data-tab="'+t+'"]');if(b)b.style.display='none'};
if(NXV==='aprovacoes'){['compradores','times','categorias','acessos'].forEach(hide);
var eq=el('ap_lista_equipe');if(eq){eq.style.display='none';if(eq.previousElementSibling)eq.previousElementSibling.style.display='none'}
var inp=el('ap_nome_aprovador');if(inp&&NXC&&NXC.nome){inp.value=NXC.nome;inp.readOnly=true;if(inp.parentNode)inp.parentNode.style.display='none'}
var tb=document.querySelector('.topbar b');if(tb)tb.textContent='Minhas aprovações';
tab('aprovacoes')}
else if(NXV==='admin'){hide('aprovacoes');var tb2=document.querySelector('.topbar b');if(tb2)tb2.textContent='Acessos e compradores';tab('acessos')}
}
boot();aplicarView();
'''

def patch_8784_v2(html):
    a = '<button class="tab" data-tab="aprovacoes" onclick="tab(\'aprovacoes\')">Minhas Aprovações</button>'
    assert html.count(a) == 1
    html = html.replace(a, a + HTML_TAB_BTN)
    a = '<div id="ap_lista_equipe"></div>\n</div>'
    assert html.count(a) == 1, "ap_lista_equipe"
    html = html.replace(a, a + "\n" + HTML_SECTION)
    a = "<b>Central de Compradores &middot; Nexo</b>"
    assert html.count(a) == 1
    html = html.replace(a, patches.logo(w=28, h=20, fs=15, n=84) + "<b>Acessos e compradores</b>")
    a = "['compradores','times','categorias','aprovacoes'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});"
    assert html.count(a) == 1, "tab()"
    html = html.replace(a, "['compradores','times','categorias','aprovacoes','acessos'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});if(t==='acessos')renderAcessos();")
    a = "function renderAlerta(){var box=el('alerta_card');if(!D.categorias_sem_comprador.length){"
    assert html.count(a) == 1, "renderAlerta"
    html = html.replace(a, "function renderAlerta(){var box=el('alerta_card');if(NXV==='aprovacoes'||!D.categorias_sem_comprador.length){")
    html = html.replace("<b>&#9888; Categorias sem comprador:</b>", "<b>Categorias sem comprador:</b>")
    a = "\nboot();\n</script>"
    assert html.count(a) == 1, "boot tail"
    html = html.replace(a, "\n" + JS + "</script>")
    html = html.replace("</style>", CSS + "</style>", 1)
    # nome do aprovador vindo do contexto do usuario logado
    a = "var sel=el('ap_nome_aprovador');\nif(sel && !sel.value && localStorage.getItem('nx_nome_aprovador'))"
    assert html.count(a) == 1, "onEntrarAba"
    html = html.replace(a, "var sel=el('ap_nome_aprovador');\nif(sel && !sel.value && NXC && NXC.nome) sel.value=NXC.nome;\nif(sel && !sel.value && localStorage.getItem('nx_nome_aprovador'))")
    return html
