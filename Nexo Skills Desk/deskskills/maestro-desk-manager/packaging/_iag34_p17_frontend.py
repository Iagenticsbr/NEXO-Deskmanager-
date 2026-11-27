"""IAG-34 - Parte 3: front-end da tela do aprovador indicado, no mesmo
Maestro 008784 (nova aba "Minhas Aprovações").

Uso: python _iag34_p17_frontend.py [--apply]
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
bkdir = os.path.join("backups", "IAG-34-P17-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
ph = blocos["PARSE_Page_Html"]
html = ph["jsonata"]
len_antes = len(html)

ANCORA_TABS = '<button class="tab" data-tab="categorias" onclick="tab(\'categorias\')">Categorias</button>'
assert html.count(ANCORA_TABS) == 1
NOVO_TABS = ANCORA_TABS + '\n<button class="tab" data-tab="aprovacoes" onclick="tab(\'aprovacoes\')">Minhas Aprovações</button>'
assert html.count(NOVO_TABS) == 0
html = html.replace(ANCORA_TABS, NOVO_TABS, 1)
L("PASSO 1 OK: aba 'Minhas Aprovações' adicionada")

ANCORA_TBCATEGORIAS_FIM = (
    '<div id="tb_categorias" style="display:none">\n'
    '<h2>Categorias</h2>\n'
    '<p class="sub">Comprador padrão de cada categoria (usado na roteirização automática da RC aprovada).</p>\n'
    '<div id="lista_categorias"></div>\n'
    '</div>\n'
)
assert html.count(ANCORA_TBCATEGORIAS_FIM) == 1
NOVO_APOS_CATEGORIAS = (
    ANCORA_TBCATEGORIAS_FIM +
    '<div id="tb_aprovacoes" style="display:none">\n'
    '<h2>Minhas Aprovações</h2>\n'
    '<p class="sub">RCs pendentes em que você é o aprovador indicado. Aprovar libera a RC para a fila do comprador da categoria; reprovar devolve ao solicitante com o motivo.</p>\n'
    '<div class="frm2" style="margin-bottom:14px">\n'
    '<div><label for="ap_nome_aprovador">Eu sou (nome do aprovador)</label><input id="ap_nome_aprovador" type="text" placeholder="Digite seu nome" onchange="carregarPendenciasAprovador()"></div>\n'
    '</div>\n'
    '<div id="ap_lista_pendentes"></div>\n'
    '<h2 style="margin-top:20px;font-size:14px">RCs da equipe (somente leitura)</h2>\n'
    '<div id="ap_lista_equipe"></div>\n'
    '</div>\n'
)
assert html.count(NOVO_APOS_CATEGORIAS) == 0
html = html.replace(ANCORA_TBCATEGORIAS_FIM, NOVO_APOS_CATEGORIAS, 1)
L("PASSO 2 OK: conteudo da aba 'Minhas Aprovações' inserido")

ANCORA_TABFN = "function tab(t){document.querySelectorAll('.tab').forEach(function(b){b.classList.toggle('ativa',b.dataset.tab===t)});['compradores','times','categorias'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});if(t==='times')renderTimes();if(t==='categorias')renderCategorias();}"
assert html.count(ANCORA_TABFN) == 1
NOVO_TABFN = "function tab(t){document.querySelectorAll('.tab').forEach(function(b){b.classList.toggle('ativa',b.dataset.tab===t)});['compradores','times','categorias','aprovacoes'].forEach(function(x){el('tb_'+x).style.display=x===t?'block':'none'});if(t==='times')renderTimes();if(t==='categorias')renderCategorias();if(t==='aprovacoes')onEntrarAbaAprovacoes();}"
assert html.count(NOVO_TABFN) == 0
html = html.replace(ANCORA_TABFN, NOVO_TABFN, 1)
L("PASSO 3 OK: tab() atualizada")

ANCORA_BOOT_CALL = "document.addEventListener('keydown',function(e){if(e.key==='Escape')fechar('ov_edicao')});\nboot();"
assert html.count(ANCORA_BOOT_CALL) == 1
NOVAS_FUNCS = '''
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
''' + ANCORA_BOOT_CALL
assert html.count(NOVAS_FUNCS) == 0
html = html.replace(ANCORA_BOOT_CALL, NOVAS_FUNCS, 1)
L("PASSO 4 OK: funcoes JS adicionadas")

ph["jsonata"] = html
L("Tamanho PARSE_Page_Html: antes=%d depois=%d" % (len_antes, len(html)))

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois)
L("TRAVA_OK: nenhum bloco removido")

blocos_script = re.findall(r"<script>(.*?)</script>", html, re.S)
assert blocos_script
with open("_iag34_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(blocos_script[-1])
r = subprocess.run(["node", "--check", "_iag34_js_extraido.js"], capture_output=True, text=True)
assert r.returncode == 0, "node --check falhou: %s" % r.stderr
L("TRAVA_OK: node --check no JS final OK")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo
L("TRAVA_OK: round-trip confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido.")
    open("_iag34_p17_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
sucesso = False
for tent in range(1, 60):
    try:
        raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200" % tent)
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError):
        L("TENTATIVA %d -> ERRO CONEXAO" % tent)
        time.sleep(1 + tent * 0.5)
if not sucesso:
    L("FALHOU")
    open("_iag34_p17_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ph2 = b2["PARSE_Page_Html"]["jsonata"]
ok1 = 'data-tab="aprovacoes"' in ph2
ok2 = "function carregarPendenciasAprovador" in ph2
L("VERIFICACAO: aba_ok=%s funcoes_ok=%s" % (ok1, ok2))
open("_iag34_p17_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
