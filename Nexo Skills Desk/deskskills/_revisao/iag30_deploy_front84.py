"""IAG-30 frontend 8784: aba 'Centros de custo' (master) com upload CSV + validacao de colunas,
view NX_VIEW='centros'. Reusa parseCSV ja existente no 8784.
Uso: python iag30_deploy_front84.py [--apply]"""
import sys, json
from dm_deploy import pull, backup, put, node_check

APPLY = "--apply" in sys.argv
CHAVE = "8784"
BLOCO = "PARSE_Page_Html"

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
h = by[BLOCO]["jsonata"]
assert "tb_centros" not in h, "ja aplicado?"

# 1) botao de aba (apos 'minhas')
TAB_ANC = '<button class="tab" data-tab="minhas" onclick="tab(\'minhas\')">Minhas requisições</button>'
assert h.count(TAB_ANC) == 1
h = h.replace(TAB_ANC, TAB_ANC + '<button class="tab" data-tab="centros" onclick="tab(\'centros\')">Centros de custo</button>', 1)

# 2) painel
PANEL = ('<div id="tb_centros" style="display:none">'
         '<h2>Centros de custo (ERP)</h2>'
         '<p class="sub">Suba uma planilha CSV (ou XLSX exportado como CSV) com as colunas <b>empresa; unidade; codigo; descricao; pai; ativo</b>. A hierarquia (empresa &rarr; unidade &rarr; centro de custo) passa a aparecer no formulário da RC como seletor em cascata. Inativos não aparecem para seleção.</p>'
         '<div class="acao-bar" style="margin-top:0"><button class="btn sec mini" type="button" onclick="el(\'cc_arquivo\').click()">Importar planilha (CSV)</button>'
         '<input id="cc_arquivo" type="file" accept=".csv,text/csv,text/plain" style="display:none" onchange="lerCSVCentros(this)">'
         '<button class="btn ghost mini" type="button" onclick="modeloCSVCentros()">Baixar modelo</button>'
         '<button class="btn ghost mini" type="button" onclick="carregarCentros()">Atualizar</button></div>'
         '<div id="cc_preview"></div><div id="cc_lista" class="tw"></div></div>')
PANEL_ANC = '<div id="mq_lista"><div class="spin">Carregando…</div></div></div>'
assert h.count(PANEL_ANC) == 1, "ancora painel minhas nao unica"
h = h.replace(PANEL_ANC, PANEL_ANC + PANEL, 1)

# 3) JS
JS = r'''
var CC=[],CC_LINHAS=[];
async function carregarCentros(){var box=el('cc_lista');box.innerHTML='<div class="spin">Carregando…</div>';
var r=await api({acao:'ListarCentrosCusto'});
if(r.ok!=='S'){box.innerHTML='<div class="empty">'+esc(r.erro||'Erro.')+'</div>';return}
try{CC=JSON.parse(r.centros_json||'[]')}catch(e){CC=[]}
if(!CC.length){box.innerHTML='<div class="empty">Nenhum centro de custo carregado. Importe uma planilha CSV.</div>';return}
var porEmp={};CC.forEach(function(c){var e=c.empresa||'(sem empresa)';var u=c.unidade||'(sem unidade)';porEmp[e]=porEmp[e]||{};porEmp[e][u]=porEmp[e][u]||[];porEmp[e][u].push(c)});
box.innerHTML=Object.keys(porEmp).sort().map(function(e){return '<div class="linha-c" style="flex-direction:column;align-items:stretch"><div class="nome">'+esc(e)+'</div>'+Object.keys(porEmp[e]).sort().map(function(u){return '<div style="margin:4px 0 2px;font-size:12px;color:var(--faint)">'+esc(u)+'</div><div class="chips-wrap">'+porEmp[e][u].map(function(c){return '<span class="chip blue">'+esc(c.codigo)+' · '+esc(c.descricao)+'</span>'}).join(' ')+'</div>'}).join('')+'</div>'}).join('')+'<p class="sub" style="margin-top:8px">'+CC.length+' centro(s) de custo ativo(s).</p>';
}
function lerCSVCentros(inp){var f=inp.files&&inp.files[0];if(!f)return;var rd=new FileReader();rd.onload=function(){var rows=parseCSV(String(rd.result||''));inp.value='';if(!rows.length){toast('Arquivo vazio.',true);return}
var h=rows[0].map(function(x){return x.trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')});
var need=['codigo','descricao'];var falta=need.filter(function(k){return h.indexOf(k)<0});
if(falta.length){el('cc_preview').innerHTML='<div class="box-err">A planilha precisa das colunas: empresa; unidade; codigo; descricao; pai; ativo. Faltou: '+esc(falta.join(', '))+'.</div>';return}
var ix={};['empresa','unidade','codigo','descricao','pai','ativo'].forEach(function(k){ix[k]=h.indexOf(k)});
CC_LINHAS=rows.slice(1).map(function(r,i){return {n:i+2,empresa:(r[ix.empresa]||'').trim(),unidade:(r[ix.unidade]||'').trim(),codigo:(r[ix.codigo]||'').trim(),descricao:(r[ix.descricao]||'').trim(),pai:(r[ix.pai]||'').trim(),ativo:(r[ix.ativo]||'S').trim()}}).filter(function(x){return x.codigo||x.descricao});
el('cc_preview').innerHTML=CC_LINHAS.length?'<div class="box-ok">'+CC_LINHAS.length+' linha(s) lidas de <b>'+esc(f.name)+'</b>. <button class="btn mini" type="button" onclick="importarCentros()" style="margin-left:8px">Confirmar importação</button> <button class="btn ghost mini" type="button" onclick="CC_LINHAS=[];el(\'cc_preview\').innerHTML=\'\'">Cancelar</button></div>':'<div class="box-err">Nenhuma linha válida (codigo/descricao).</div>'};rd.readAsText(f,'utf-8')}
async function importarCentros(){var box=el('cc_preview');box.innerHTML='<div class="box-ok">Importando '+CC_LINHAS.length+' linha(s)…</div>';
var r=await api({acao:'ImportarCentrosCusto',linhas:CC_LINHAS});
if(r.ok!=='S'){box.innerHTML='<div class="box-err">Falha: '+esc(r.erro||'')+'</div>';return}
var inv=[];try{inv=JSON.parse(r.invalidos_json||'[]')}catch(e){}
box.innerHTML='<div class="box-ok"><b>'+esc(r.criados)+'</b> centro(s) de custo importado(s).'+(inv.length?' <b>'+inv.length+'</b> linha(s) com problema:<ul style="margin:6px 0 0 18px">'+inv.slice(0,10).map(function(x){return '<li>Linha '+esc(x.linha)+': '+esc(x.motivo)+'</li>'}).join('')+'</ul>':'')+'</div>';CC_LINHAS=[];carregarCentros()}
function modeloCSVCentros(){var blob=new Blob(['\uFEFFempresa;unidade;codigo;descricao;pai;ativo\nAcme;Matriz;TI-100;Tecnologia;;S\nAcme;Matriz;TI-110;Infraestrutura;TI-100;S\nAcme;Filial SP;ADM-200;Administrativo;;S\n'],{type:'text/csv;charset=utf-8'});var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='modelo-centros-custo.csv';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500)}
'''
INIT_ANC = "if(NXV==='minhas'){aplicarView()}else{boot();aplicarView()}"
assert h.count(INIT_ANC) == 1, "ancora init (minhas) nao encontrada"
h = h.replace(INIT_ANC, JS + "\n" + INIT_ANC, 1)

# 4) tab(): incluir 'centros'
TAB_LIST = "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores','minhas']"
assert h.count(TAB_LIST) == 1
h = h.replace(TAB_LIST, "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores','minhas','centros']", 1)
TAB_HOOK = "if(t==='minhas')carregarMinhas();"
assert h.count(TAB_HOOK) == 1
h = h.replace(TAB_HOOK, TAB_HOOK + "if(t==='centros')carregarCentros();", 1)

# 5) aplicarView(): view 'centros' (master)
VIEWS_ANC = "aprovacoes:['aprovacoes'],minhas:['minhas']};"
assert h.count(VIEWS_ANC) == 1
h = h.replace(VIEWS_ANC, "aprovacoes:['aprovacoes'],minhas:['minhas'],centros:['centros']};", 1)
TIT_ANC = "aprovacoes:'Minhas aprovações',minhas:'Minhas requisições'};"
assert h.count(TIT_ANC) == 1
h = h.replace(TIT_ANC, "aprovacoes:'Minhas aprovações',minhas:'Minhas requisições',centros:'Centros de custo'};", 1)

node_check(h, "8784_centros")
by[BLOCO]["jsonata"] = h
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == [BLOCO], difs
print("node --check OK | %s -> %d bytes | difs=%s" % (BLOCO, len(h), difs))

if not APPLY:
    print("DRY-RUN")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-30-8784-FRONT")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
assert {b["name"]: b for b in f2["config"]}[BLOCO]["jsonata"] == h
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
