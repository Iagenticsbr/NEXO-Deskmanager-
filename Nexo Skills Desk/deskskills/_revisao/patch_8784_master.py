"""Portal master (8784): abas Fluxo de aprovacao + Fornecedores, views por menu, backend LerConfigNexo etc."""
import sys, json
from dm_deploy import pull, backup, put, node_check
import master_backend

CSS = '''.sw{position:relative;display:inline-block;width:46px;height:26px;flex-shrink:0}.sw input{opacity:0;position:absolute;inset:0;width:100%;height:100%;margin:0;cursor:pointer;z-index:2}.sw .trk{position:absolute;inset:0;background:#C9D0DC;border-radius:99px;transition:.18s}.sw .trk:before{content:"";position:absolute;left:3px;top:3px;width:20px;height:20px;background:#fff;border-radius:50%;transition:.18s;box-shadow:0 1px 3px rgba(6,14,40,.3)}.sw input:checked+.trk{background:var(--vibrante)}.sw input:checked+.trk:before{transform:translateX(20px)}.sw input:focus-visible+.trk{outline:2px solid var(--vibrante);outline-offset:2px}.sw input:disabled+.trk{opacity:.5}
.fo-tb{width:100%;border-collapse:collapse;margin-top:12px}.fo-tb th,.fo-tb td{padding:9px 10px;text-align:left;border-bottom:1px solid var(--line-soft);font-size:13px}.fo-tb th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--faint);background:var(--cinza)}.tw{overflow-x:auto}.box-ok{background:var(--oksf);color:#065f2b;border-radius:var(--r-sm);padding:12px 14px;margin-top:12px;font-size:13px}.box-err{background:var(--errsf);color:#8a1c14;border-radius:var(--r-sm);padding:12px 14px;margin-top:12px;font-size:13px}
'''

TAB_BTN_OLD = '<button class="tab" data-tab="acessos" onclick="tab(\'acessos\')">Acessos</button>'
TAB_BTN_NEW = TAB_BTN_OLD + '<button class="tab" data-tab="fluxo" onclick="tab(\'fluxo\')">Fluxo de aprovação</button><button class="tab" data-tab="fornecedores" onclick="tab(\'fornecedores\')">Fornecedores</button>'

PANEL_ANCHOR = '<div id="lista_acessos"></div>\n</div>\n'
PANELS = '''<div id="tb_fluxo" style="display:none">
<h2>Aprovação do gestor da área</h2>
<p class="sub">Ligado: o solicitante escolhe o gestor no campo <b>Sugerir aprovador</b> e a RC só segue para compras depois que ele aprovar. Desligado: o campo some do formulário e a RC segue direto para a alçada e para compras. Cada cliente decide.</p>
<div class="linha-c"><div class="info"><div class="nome">Exigir aprovação do gestor</div><div class="mail" id="fx_estado">Carregando…</div></div><label class="sw" title="Ligar ou desligar"><input type="checkbox" id="fx_toggle" role="switch" aria-label="Exigir aprovação do gestor" onchange="salvarFluxo()" disabled><span class="trk"></span></label></div>
<h2 style="margin-top:22px;font-size:14px">Gestores que aparecem em “Sugerir aprovador”</h2>
<p class="sub">São as pessoas com o perfil Gestor na aba Acessos (menu Equipe e acessos).</p>
<div id="fx_gestores"></div>
</div>
<div id="tb_fornecedores" style="display:none">
<h2>Base de fornecedores</h2>
<p class="sub">Fornecedores cadastrados que podem ser convidados nas cotações. Suba uma planilha CSV com as colunas <b>nome; cnpj; email; categoria</b> — duplicados (CNPJ, e-mail ou nome) são ignorados.</p>
<div class="acao-bar" style="margin-top:0"><input id="fo_busca" type="text" placeholder="Buscar por nome, CNPJ ou categoria" aria-label="Buscar fornecedor" oninput="renderFornecedores()" style="max-width:320px"><button class="btn sec mini" type="button" onclick="el('fo_arquivo').click()">Importar planilha (CSV)</button><input id="fo_arquivo" type="file" accept=".csv,text/csv,text/plain" style="display:none" onchange="lerCSV(this)"><button class="btn ghost mini" type="button" onclick="modeloCSV()">Baixar modelo</button></div>
<div id="fo_preview"></div>
<div id="lista_fornecedores" class="tw"></div>
</div>
'''

JS_NEW = '''
var FX_GESTORES=[];
async function carregarFluxo(){
var r=await api({acao:'LerConfigNexo'});var t=el('fx_toggle');
if(r.ok!=='S'){el('fx_estado').textContent='Erro: '+(r.erro||'');return}
var c={};try{c=JSON.parse(r.config_json||'{}')}catch(e){}
var on=((c.aprovacao_gestor||{}).ativo||'N')==='S';t.checked=on;t.disabled=false;estadoFluxo(on);
var p=await api({acao:'ListarPerfis'});try{FX_GESTORES=JSON.parse(p.perfis_json||'[]').filter(function(x){return x.ativo&&x.perfis.indexOf('gestor')>-1})}catch(e){FX_GESTORES=[]}
el('fx_gestores').innerHTML=FX_GESTORES.length?FX_GESTORES.map(function(g){return '<div class="linha-c"><div class="info"><div class="nome">'+esc(g.alias||g.nome||g.email)+'</div><div class="mail">'+esc(g.email)+'</div></div></div>'}).join(''):'<div class="callout">Nenhum gestor cadastrado. Enquanto não houver, o campo não aparece no formulário mesmo com o fluxo ligado. Libere o perfil Gestor em Equipe e acessos.</div>';
}
function estadoFluxo(on){el('fx_estado').textContent=on?'Ligado — RCs passam pelo gestor indicado antes de seguir.':'Desligado — RCs seguem direto para a alçada e compras.'}
async function salvarFluxo(){var t=el('fx_toggle');t.disabled=true;var on=t.checked;
var r=await api({acao:'SalvarConfigNexo',chave:'aprovacao_gestor',ativo:on?'S':'N'});t.disabled=false;
if(r.ok==='S'){estadoFluxo(on);toast(on?'Aprovação do gestor ligada.':'Aprovação do gestor desligada.')}else{t.checked=!on;toast(r.erro||'Falha ao salvar.',true)}}
var FORN=[],FO_LINHAS=[];
async function carregarFornecedores(){el('lista_fornecedores').innerHTML='<div class="spin">Carregando…</div>';var r=await api({acao:'ListarFornecedores'});
if(r.ok!=='S'){el('lista_fornecedores').innerHTML='<div class="empty">Erro: '+esc(r.erro||'')+'</div>';return}
try{FORN=JSON.parse(r.fornecedores_json||'[]')}catch(e){FORN=[]}renderFornecedores()}
function renderFornecedores(){var q=((el('fo_busca')||{}).value||'').toLowerCase();var l=FORN.filter(function(f){return !q||(f.nome+' '+f.cnpj+' '+f.categoria+' '+f.email).toLowerCase().indexOf(q)>-1});
el('lista_fornecedores').innerHTML=l.length?'<table class="fo-tb"><thead><tr><th>Fornecedor</th><th>CNPJ</th><th>E-mail</th><th>Categoria</th></tr></thead><tbody>'+l.map(function(f){return '<tr><td><b>'+esc(f.nome)+'</b></td><td>'+esc(f.cnpj||'—')+'</td><td>'+esc(f.email||'—')+'</td><td>'+(f.categoria?'<span class="chip blue">'+esc(f.categoria)+'</span>':'—')+'</td></tr>'}).join('')+'</tbody></table><p class="sub" style="margin-top:8px">'+l.length+' fornecedor(es)</p>':'<div class="empty">Nenhum fornecedor encontrado.</div>'}
function parseCSV(txt){txt=txt.replace(/^\\uFEFF/,'');var first=txt.split(/\\r?\\n/)[0]||'';var sep=(first.split(';').length>=first.split(',').length)?';':',';var rows=[],row=[],cur='',q=false;
for(var i=0;i<txt.length;i++){var ch=txt[i];if(q){if(ch==='"'){if(txt[i+1]==='"'){cur+='"';i++}else q=false}else cur+=ch}else if(ch==='"')q=true;else if(ch===sep){row.push(cur);cur=''}else if(ch==='\\n'||ch==='\\r'){if(ch==='\\r'&&txt[i+1]==='\\n')i++;row.push(cur);cur='';if(row.join('').trim())rows.push(row);row=[]}else cur+=ch}
row.push(cur);if(row.join('').trim())rows.push(row);return rows}
function lerCSV(inp){var f=inp.files&&inp.files[0];if(!f)return;var rd=new FileReader();rd.onload=function(){var rows=parseCSV(String(rd.result||''));inp.value='';if(!rows.length){toast('Arquivo vazio.',true);return}
var h=rows[0].map(function(x){return x.trim().toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')});var tem=h.indexOf('nome')>-1||h.indexOf('fornecedor')>-1;var ix={nome:0,cnpj:1,email:2,categoria:3};
if(tem){['nome','cnpj','email','categoria'].forEach(function(k){var j=h.indexOf(k);if(k==='nome'&&j<0)j=h.indexOf('fornecedor');if(j>-1)ix[k]=j});rows=rows.slice(1)}
FO_LINHAS=rows.map(function(r,i){return {n:i+(tem?2:1),nome:(r[ix.nome]||'').trim(),cnpj:(r[ix.cnpj]||'').trim(),email:(r[ix.email]||'').trim(),categoria:(r[ix.categoria]||'').trim()}}).filter(function(x){return x.nome||x.cnpj||x.email});
el('fo_preview').innerHTML=FO_LINHAS.length?'<div class="box-ok">'+FO_LINHAS.length+' linha(s) lidas de <b>'+esc(f.name)+'</b>. <button class="btn mini" type="button" onclick="importarFornecedores()" style="margin-left:8px">Confirmar importação</button> <button class="btn ghost mini" type="button" onclick="FO_LINHAS=[];el(\\'fo_preview\\').innerHTML=\\'\\'">Cancelar</button></div>':'<div class="box-err">Nenhuma linha válida encontrada. Use as colunas nome; cnpj; email; categoria.</div>'};rd.readAsText(f,'utf-8')}
async function importarFornecedores(){var lote=FO_LINHAS.slice(),tot={c:0,e:0,inv:[]};var box=el('fo_preview');
for(var i=0;i<lote.length;i+=40){box.innerHTML='<div class="box-ok">Importando '+Math.min(i+40,lote.length)+' de '+lote.length+'…</div>';var r=await api({acao:'ImportarFornecedores',linhas:lote.slice(i,i+40)});
if(r.ok!=='S'){box.innerHTML='<div class="box-err">Falha: '+esc(r.erro||'')+'</div>';return}tot.c+=Number(r.criados||0);tot.e+=Number(r.existentes||0);try{tot.inv=tot.inv.concat(JSON.parse(r.invalidos_json||'[]'))}catch(e){}}
FO_LINHAS=[];box.innerHTML='<div class="box-ok"><b>'+tot.c+'</b> criado(s), <b>'+tot.e+'</b> já existia(m), <b>'+tot.inv.length+'</b> com problema.'+(tot.inv.length?'<ul style="margin:8px 0 0 18px">'+tot.inv.slice(0,10).map(function(x){return '<li>Linha '+esc(x.linha)+': '+esc(x.motivo)+'</li>'}).join('')+'</ul>':'')+'</div>';carregarFornecedores()}
function modeloCSV(){var blob=new Blob(['\\uFEFFnome;cnpj;email;categoria\\nExemplo Ltda;12.345.678/0001-90;contato@exemplo.com.br;TI e Tecnologia\\n'],{type:'text/csv;charset=utf-8'});var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='modelo-fornecedores.csv';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500)}
'''


def patch_html(h):
    assert h.count("</style>") >= 1
    h = h.replace("</style>", CSS + "</style>", 1)
    assert h.count(TAB_BTN_OLD) == 1
    h = h.replace(TAB_BTN_OLD, TAB_BTN_NEW)
    assert h.count(PANEL_ANCHOR) == 1
    h = h.replace(PANEL_ANCHOR, PANEL_ANCHOR + PANELS)
    a = "['compradores','times','categorias','aprovacoes','acessos'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});"
    assert h.count(a) == 1
    h = h.replace(a, "['compradores','times','categorias','aprovacoes','acessos','fluxo','fornecedores'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});if(t==='fluxo')carregarFluxo();if(t==='fornecedores')carregarFornecedores();")
    # views
    a = h.index("function aplicarView(){")
    b = h.index("boot();aplicarView();")
    novo = '''function aplicarView(){
var VIEWS={admin:['acessos','compradores','times','categorias'],fluxo:['fluxo'],fornecedores:['fornecedores'],aprovacoes:['aprovacoes']};
var TIT={admin:'Equipe e acessos',fluxo:'Fluxo de aprovação',fornecedores:'Base de fornecedores',aprovacoes:'Minhas aprovações'};
var v=VIEWS[NXV];if(!v)return;
document.querySelectorAll('.tab').forEach(function(b){b.style.display=v.indexOf(b.dataset.tab)>-1?'':'none'});
var bar=document.querySelector('.tabs');if(bar&&v.length===1)bar.style.display='none';
var tb=document.querySelector('.topbar b');if(tb)tb.textContent=TIT[NXV];
if(NXV==='aprovacoes'){var eq=el('ap_lista_equipe');if(eq){eq.style.display='none';if(eq.previousElementSibling)eq.previousElementSibling.style.display='none'}
var inp=el('ap_nome_aprovador');if(inp&&NXC&&(NXC.alias||NXC.nome)){inp.value=NXC.alias||NXC.nome;inp.readOnly=true;if(inp.parentNode)inp.parentNode.style.display='none'}}
tab(v[0])}
'''
    h = h[:a] + novo + JS_NEW.replace("\\\\", "\\") + h[b:]
    return h


def main(apply):
    d, fluxo, token = pull("8784")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    by = {b["name"]: b for b in fluxo["config"]}
    by["PARSE_Page_Html"]["jsonata"] = patch_html(by["PARSE_Page_Html"]["jsonata"])
    node_check(by["PARSE_Page_Html"]["jsonata"], "8784master")
    fluxo = master_backend.add_cases(fluxo)
    for b in fluxo["config"]:
        if b["name"].startswith("PARSE_") and b["name"] in ("PARSE_LerConfigNexo", "PARSE_SalvarConfigNexo", "PARSE_ListarFornecedores", "PARSE_ImportarFornecedores"):
            compile(b["jsonata"].split("\n", 1)[1], b["name"], "exec")
    difs = [x["name"] for x in fluxo["config"] if x["name"] not in [o["name"] for o in orig["config"]] or x != next(o for o in orig["config"] if o["name"] == x["name"])]
    print("blocos alterados/novos:", difs)
    if not apply:
        return
    bk = backup("8784", d, "REV-MASTER")
    n = put("8784", fluxo, token)
    d2, f2, _ = pull("8784", token)
    assert "PARSE_ImportarFornecedores" in [b["name"] for b in f2["config"]]
    assert "carregarFluxo" in next(b for b in f2["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
