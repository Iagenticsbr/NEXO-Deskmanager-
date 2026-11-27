"""IAG-38 - Parte 3: front-end da Central de Compradores (PARSE_Page_Html no
Maestro 008784). 3 visoes pedidas pela spec: Compradores (lista + editar
vinculos), Times, Categorias (com alerta de categorias sem comprador).

Decisao de design: 1 pagina com abas (mesmo padrao visual dos outros
Maestros do sistema -- Hanken Grotesk, cores do design system
--escuro/--vibrante/--azul etc, copiado do 8195/8162 para consistencia).
"Visao por comprador" e a tela principal (lista + modal de edicao);
"Times" e "Categorias" sao abas de leitura agregada (quem atende cada
time/categoria), já que o vinculo de verdade e editado por comprador.

Uso:
  python _iag38_p4_frontend.py            -> dry-run (nao grava)
  python _iag38_p4_frontend.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, re, subprocess
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "008784"

log = []
def L(m):
    log.append(m)
    print(m)

token = login()
raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-38-P4-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

WEBHOOK_URL = d["TMaestro"]["Token"]

HTML = r'''<!DOCTYPE htm>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<title>Central de Compradores | Desk Manager</title>
<style>:root{--escuro:#060E28;--vibrante:#0237FF;--azul:#0062FF;--claro:#A9DBFF;--cinza:#EEF2FB;--white:#FFFFFF;--mut:#4A5565;--faint:#8B96A8;--line:rgba(6,14,40,.10);--line-soft:rgba(6,14,40,.06);--ok:#009B3A;--oksf:#E4F3EA;--warn:#B9770E;--warnsf:#FAF0D6;--err:#D92D20;--errsf:#FDEBEC;--font:'Hanken Grotesk',system-ui,sans-serif;--r:16px;--r-sm:10px;--shadow:0 1px 2px rgba(6,14,40,.04),0 10px 28px rgba(6,14,40,.07)}*{box-sizing:border-box;margin:0;padding:0}body{font-family:var(--font);background:var(--cinza);color:var(--escuro);font-size:14px;line-height:1.5}
.topbar{background:rgba(255,255,255,.85);border-bottom:1px solid var(--line);padding:14px 24px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;position:sticky;top:0;z-index:30}
.topbar b{font-size:15.5px;font-weight:600;margin-right:auto}
.btn{background:var(--vibrante);color:#fff;border:0;border-radius:var(--r-sm);padding:10px 18px;font-size:13.5px;font-weight:600;cursor:pointer;font-family:var(--font)}
.btn.sec{background:var(--white);color:var(--vibrante);border:1px solid var(--claro)}
.btn.ghost{background:var(--white);color:var(--mut);border:1px solid var(--line)}
.btn.danger{background:var(--err)}
.btn.mini{padding:7px 13px;font-size:12.5px;border-radius:9px}
.btn:disabled{opacity:.5;cursor:default}
.wrap{max-width:1100px;margin:24px auto;padding:0 20px}
.card{background:var(--white);border:1px solid var(--line);border-radius:var(--r);padding:22px;margin-bottom:18px;box-shadow:var(--shadow)}
h2{font-size:16.5px;font-weight:600;margin-bottom:4px}
.sub{color:var(--mut);font-size:12.5px;margin-bottom:14px}
.tabs{display:flex;gap:4px;margin-bottom:16px;border-bottom:1px solid var(--line)}
.tab{padding:10px 14px;border:0;background:none;font-size:13.5px;font-weight:600;color:var(--faint);cursor:pointer;border-bottom:2.5px solid transparent;font-family:var(--font)}
.tab.ativa{color:var(--vibrante);border-bottom-color:var(--vibrante)}
.empty{color:var(--faint);font-size:13px;padding:28px 14px;text-align:center;background:var(--cinza);border-radius:var(--r-sm)}
.callout{border-left:3px solid var(--warn);background:var(--warnsf);border-radius:0 var(--r-sm) var(--r-sm) 0;padding:13px 16px;margin-bottom:14px;font-size:13px}
.linha-c{display:flex;align-items:center;gap:12px;padding:14px 0;border-top:1px solid var(--line-soft);flex-wrap:wrap}
.linha-c:first-child{border-top:0}
.linha-c .info{flex:1;min-width:220px}
.linha-c .nome{font-weight:600}
.linha-c .mail{font-size:12px;color:var(--mut)}
.chip{display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:99px;font-size:11.5px;font-weight:600;background:var(--cinza);color:var(--mut)}
.chip.blue{background:var(--claro);color:var(--vibrante)}
.chip.ok{background:var(--oksf);color:var(--ok)}
.chip.warn{background:var(--warnsf);color:var(--warn)}
.chips-wrap{display:flex;gap:6px;flex-wrap:wrap;margin-top:4px}
label{display:block;font-size:12px;color:var(--mut);font-weight:600;margin:14px 0 5px}
input,select{width:100%;padding:10px 13px;border:1px solid var(--line);border-radius:var(--r-sm);font-size:13.5px;font-family:var(--font);background:var(--white)}
.frm2{display:grid;grid-template-columns:1fr 1fr;gap:0 14px}
.acao-bar{display:flex;gap:10px;margin-top:18px;flex-wrap:wrap;align-items:center}
.overlay{position:fixed;inset:0;background:rgba(6,14,40,.55);z-index:50;display:none;align-items:flex-start;justify-content:center;overflow:auto;padding:32px 12px}
.overlay.aberto{display:flex}
.painel{background:var(--white);border-radius:20px;max-width:620px;width:100%;padding:22px 26px;position:relative}
.fechar{position:absolute;top:18px;right:18px;background:var(--cinza);border:0;border-radius:9px;width:32px;height:32px;font-size:16px;cursor:pointer;color:var(--mut)}
.cat-pick{display:flex;align-items:center;gap:8px;padding:8px 0;border-top:1px solid var(--line-soft)}
.cat-pick:first-child{border-top:0}
.cat-pick input[type=text]{flex:1}
.cat-pick label{display:flex;align-items:center;gap:4px;font-size:11.5px;margin:0;white-space:nowrap}
.cat-pick input[type=checkbox]{width:auto}
#toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:var(--escuro);color:#fff;padding:12px 22px;border-radius:var(--r-sm);font-size:13.5px;z-index:99;display:none}
#toast.err{background:var(--err)}
.spin{color:var(--faint);font-size:13px;padding:20px;text-align:center}
</style>
</head>
<body>
<div class="topbar">
<b>Central de Compradores &middot; Nexo</b>
<span id="topbar_ts" style="font-size:11.5px;color:var(--faint)"></span>
<button class="btn sec mini" onclick="boot()">Atualizar</button>
</div>
<div class="wrap">
<div class="card" id="alerta_card" style="display:none">
<div class="callout" id="alerta_sem_comprador"></div>
</div>
<div class="card">
<div class="tabs">
<button class="tab ativa" data-tab="compradores" onclick="tab('compradores')">Compradores</button>
<button class="tab" data-tab="times" onclick="tab('times')">Times</button>
<button class="tab" data-tab="categorias" onclick="tab('categorias')">Categorias</button>
</div>
<div id="tb_compradores">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
<h2 style="margin:0">Compradores vinculados</h2>
<button class="btn mini" onclick="abrirEdicao()">+ Adicionar comprador</button>
</div>
<p class="sub">Cada comprador vê, de uma vez, quais categorias e times atende. Mudar um vínculo aqui muda a fila do comprador imediatamente, sem deploy.</p>
<div id="lista_compradores"></div>
</div>
<div id="tb_times" style="display:none">
<h2>Times</h2>
<p class="sub">Compradores agrupados por time atendido.</p>
<div id="lista_times"></div>
</div>
<div id="tb_categorias" style="display:none">
<h2>Categorias</h2>
<p class="sub">Comprador padrão de cada categoria (usado na roteirização automática da RC aprovada).</p>
<div id="lista_categorias"></div>
</div>
</div>
</div>

<div class="overlay" id="ov_edicao"><div class="painel">
<button class="fechar" onclick="fechar('ov_edicao')">&times;</button>
<h2 id="ed_titulo">Adicionar comprador</h2>
<div class="frm2">
<div><label for="ed_operador">Operador</label><select id="ed_operador" onchange="onOperadorChange()"></select></div>
<div><label for="ed_email">E-mail</label><input id="ed_email" type="email" disabled></div>
</div>
<label>Categorias atendidas</label>
<div id="ed_categorias_lista"></div>
<button type="button" class="btn ghost mini" style="margin-top:8px" onclick="addCategoriaEdicao()">+ Adicionar categoria</button>
<label>Times atendidos</label>
<div id="ed_times_chips" class="chips-wrap"></div>
<div class="acao-bar">
<input id="ed_time_custom" type="text" placeholder="Nome do time" style="max-width:220px">
<button type="button" class="btn ghost mini" onclick="addTimeEdicao()">Adicionar time</button>
</div>
<div class="acao-bar" style="justify-content:space-between;margin-top:20px">
<button type="button" class="btn danger mini" id="btn_remover_comprador" style="display:none" onclick="removerComprador()">Remover comprador</button>
<button class="btn" onclick="salvarComprador()">Salvar</button>
</div>
</div></div>

<div id="toast"></div>
<script>
var WEBHOOK = "__WEBHOOK_URL__";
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
function tab(t){document.querySelectorAll('.tab').forEach(function(b){b.classList.toggle('ativa',b.dataset.tab===t)});['compradores','times','categorias'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});if(t==='times')renderTimes();if(t==='categorias')renderCategorias();}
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
document.addEventListener('keydown',function(e){if(e.key==='Escape')fechar('ov_edicao')});
boot();
</script>
</body>
</html>'''

HTML = HTML.replace("__WEBHOOK_URL__", WEBHOOK_URL)

if "PARSE_Page_Html" not in blocos:
    fluxo["config"].append({"name": "PARSE_Page_Html", "jsonata": HTML, "response_model": []})
    L("Bloco PARSE_Page_Html criado")
    tree_itens = fluxo["tree"].split(";")
    caminho_false = next((x for x in tree_itens if x.endswith(".FALSE_Existe_Tipo_de_Acao")), None)
    assert caminho_false, "nao encontrei FALSE_Existe_Tipo_de_Acao na tree"
    novo_caminho = caminho_false + ".PARSE_Page_Html"
    if novo_caminho not in tree_itens:
        fluxo["tree"] += ";" + novo_caminho
    L("Tree atualizada com PARSE_Page_Html (filho de FALSE_Existe_Tipo_de_Acao)")
else:
    blocos["PARSE_Page_Html"]["jsonata"] = HTML
    L("Bloco PARSE_Page_Html ja existia -- conteudo atualizado")

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois), "algum bloco original desapareceu!"
L("TRAVA_OK: todos os blocos originais continuam presentes (total agora: %d)" % len(nomes_depois))

blocos_script = re.findall(r"<script>(.*?)</script>", HTML, re.S)
assert blocos_script, "nenhum bloco <script> encontrado"
with open("_iag38_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(blocos_script[-1])
r = subprocess.run(["node", "--check", "_iag38_js_extraido.js"], capture_output=True, text=True)
assert r.returncode == 0, "node --check falhou: %s" % r.stderr
L("TRAVA_OK: node --check no JS final OK")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag38_p4_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
MAX_TENTATIVAS = 40
for tent in range(1, MAX_TENTATIVAS + 1):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError) as e:
        L("TENTATIVA %d -> ERRO CONEXAO %s" % (tent, str(e)[:80]))
        time.sleep(1 + tent * 0.5)

if not sucesso:
    L("FALHOU apos %d tentativas." % MAX_TENTATIVAS)
    open("_iag38_p4_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "PARSE_Page_Html" in b2
ok2 = "Central de Compradores" in b2.get("PARSE_Page_Html", {}).get("jsonata", "")
L("VERIFICACAO: page_html_ok=%s titulo_ok=%s" % (ok1, ok2))
open("_iag38_p4_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
