"""IAG-37 - Parte 2 (front-end, Maestro 8195): seletor "Eu sou" (comprador
logado) + checkbox "Sou gestor de compras (ver tudo)" na topbar, persistidos
em localStorage, enviados em toda chamada de Listar.

Mudancas aditivas dentro de PARSE_Page_Html, zero remocao:
1. HTML: select "nx_eu_sou" (populado via ListarOperadoresDisponiveis do
   Maestro 008784) + checkbox "nx_sou_gestor", na topbar.
2. boot() passa a enviar chaveOperador/papel no payload de Listar.
3. Nova funcao carregarOperadoresSeletor() -- chama o Maestro 008784 (W_CENTRAL)
   e popula o select, restaurando a selecao salva em localStorage.
4. onChangeEuSou()/onChangeSouGestor() -- salvam em localStorage e re-chamam
   boot() para recarregar com o filtro novo.
5. Quando filtro_aplicado=true e ha fila_gestor_rcs/rfqs, mostra um aviso
   discreto "+N na fila do gestor" (sem exibir os itens, so avisa que
   existem -- requisito "nenhuma RC aprovada fica invisivel para todos",
   quem decide ver e o gestor, nao o comprador).

Uso:
  python _iag37_p3_frontend.py            -> dry-run (nao grava)
  python _iag37_p3_frontend.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, re, subprocess
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
TOKEN_CENTRAL_COMPRADORES = None  # resolvido abaixo via leitura do Maestro 008784

log = []
def L(m):
    log.append(m)
    print(m)

token = login()

raw_central = api_post(token, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
TOKEN_CENTRAL_COMPRADORES = json.loads(raw_central)["TMaestro"]["Token"]

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-37-P3-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
ph = blocos["PARSE_Page_Html"]
jz = ph["jsonata"]
len_antes = len(jz)

# ---------------------------------------------------------------------------
# PASSO 1: HTML -- seletor "Eu sou" + checkbox gestor na topbar
# ---------------------------------------------------------------------------
ANCORA_TOPBAR = '<button class="btn ghost mini" onclick="abrirConfig()">Configurações</button>\n<button class="btn sec mini" onclick="boot()">Atualizar</button>'
assert jz.count(ANCORA_TOPBAR) == 1, "ancora da topbar nao encontrada (ou nao e unica)"
NOVO_TOPBAR = (
    '<label style="font-size:11.5px;color:var(--mut);font-weight:600;margin:0 2px 0 8px">Eu sou</label>'
    '<select id="nx_eu_sou" style="max-width:200px;padding:7px 10px;font-size:12.5px" onchange="onChangeEuSou()"><option value="">Todos (sem filtro)</option></select>'
    '<label style="display:flex;align-items:center;gap:5px;font-size:11.5px;color:var(--mut);font-weight:600;margin:0 4px"><input type="checkbox" id="nx_sou_gestor" style="width:auto" onchange="onChangeSouGestor()"> Sou gestor de compras</label>'
    '<button class="btn ghost mini" onclick="abrirConfig()">Configurações</button>\n<button class="btn sec mini" onclick="boot()">Atualizar</button>'
)
assert jz.count(NOVO_TOPBAR) == 0
jz2 = jz.replace(ANCORA_TOPBAR, NOVO_TOPBAR, 1)
assert jz2 != jz
jz = jz2
L("PASSO 1 OK: seletor 'Eu sou' + checkbox 'gestor' inseridos na topbar")

# ---------------------------------------------------------------------------
# PASSO 2: boot() envia chaveOperador/papel + atualiza o aviso de fila_gestor
# ---------------------------------------------------------------------------
ANCORA_BOOT = "async function boot(){el('lista_rfqs').innerHTML='<div class=\"spin\">Carregando cotações…</div>';var d=await api(W95,{acao:'Listar'});if(d.ok!=='S'){el('lista_rfqs').innerHTML='<div class=\"empty\">Erro ao carregar: '+esc(d.erro||'')+'</div>';return}D=JSON.parse(d.dados_json);marcarTopbarAtualizado();"
assert jz.count(ANCORA_BOOT) == 1, "ancora de boot() nao encontrada (ou nao e unica)"
NOVO_BOOT = (
    "async function boot(){el('lista_rfqs').innerHTML='<div class=\"spin\">Carregando cotações…</div>';"
    "var chOp=localStorage.getItem('nx_chave_operador')||'';var souGestor=localStorage.getItem('nx_sou_gestor')==='1';"
    "var d=await api(W95,{acao:'Listar',chaveOperador:chOp,papel:(souGestor?'gestor':'')});"
    "if(d.ok!=='S'){el('lista_rfqs').innerHTML='<div class=\"empty\">Erro ao carregar: '+esc(d.erro||'')+'</div>';return}"
    "D=JSON.parse(d.dados_json);renderAvisoFilaGestor();marcarTopbarAtualizado();"
)
assert jz.count(NOVO_BOOT) == 0
jz2 = jz.replace(ANCORA_BOOT, NOVO_BOOT, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2 OK: boot() envia chaveOperador/papel e renderiza aviso de fila do gestor")

# ---------------------------------------------------------------------------
# PASSO 3: novas funcoes JS -- carregarOperadoresSeletor, onChangeEuSou,
# onChangeSouGestor, renderAvisoFilaGestor. Inseridas apos marcarTopbarAtualizado().
# ---------------------------------------------------------------------------
ANCORA_FUNCS = "function marcarTopbarAtualizado(){var el2=el('topbar_ultima_atualizacao');if(!el2)return;var d=new Date();var hh=String(d.getHours()).padStart(2,'0'),mm=String(d.getMinutes()).padStart(2,'0'),ss=String(d.getSeconds()).padStart(2,'0');el2.textContent='Atualizado às '+hh+':'+mm+':'+ss;}"
assert jz.count(ANCORA_FUNCS) == 1, "ancora de marcarTopbarAtualizado nao encontrada (ou nao e unica)"
W_CENTRAL = TOKEN_CENTRAL_COMPRADORES
NOVAS_FUNCS = (
    ANCORA_FUNCS +
    "var W_CENTRAL=\"" + W_CENTRAL + "\";"
    "async function carregarOperadoresSeletor(){"
    "try{var d=await api(W_CENTRAL,{acao:'ListarOperadoresDisponiveis'});var ops=[];try{ops=JSON.parse(d.operadores_json||'[]')}catch(e){}"
    "var sel=el('nx_eu_sou');if(!sel)return;var atual=localStorage.getItem('nx_chave_operador')||'';"
    "sel.innerHTML='<option value=\"\">Todos (sem filtro)</option>'+ops.map(function(o){return '<option value=\"'+esc(o.chave)+'\">'+esc(o.nome)+'</option>'}).join('');"
    "sel.value=atual;el('nx_sou_gestor').checked=localStorage.getItem('nx_sou_gestor')==='1';"
    "}catch(e){}}"
    "function onChangeEuSou(){var v=el('nx_eu_sou').value;localStorage.setItem('nx_chave_operador',v);boot();}"
    "function onChangeSouGestor(){var v=el('nx_sou_gestor').checked;localStorage.setItem('nx_sou_gestor',v?'1':'0');boot();}"
    "function renderAvisoFilaGestor(){var box=el('aviso_fila_gestor');var n=(D.fila_gestor_rcs||[]).length+(D.fila_gestor_rfqs||[]).length;"
    "if(!box)return;if(D.filtro_aplicado&&n>0){box.style.display='block';box.textContent='+'+n+' RC/RFQ fora das suas categorias — visível para o gestor de compras.';}"
    "else{box.style.display='none';}}"
)
assert jz.count(NOVAS_FUNCS) == 0
jz2 = jz.replace(ANCORA_FUNCS, NOVAS_FUNCS, 1)
assert jz2 != jz
jz = jz2
L("PASSO 3 OK: funcoes carregarOperadoresSeletor/onChangeEuSou/onChangeSouGestor/renderAvisoFilaGestor adicionadas")

# ---------------------------------------------------------------------------
# PASSO 4: box de aviso no HTML (perto do titulo "Cotacoes (RFQs)")
# ---------------------------------------------------------------------------
ANCORA_CARD_RFQS = '<div class="card">\n<h2>Cotações (RFQs)</h2>'
assert jz.count(ANCORA_CARD_RFQS) == 1, "ancora do card de RFQs nao encontrada (ou nao e unica)"
NOVO_CARD_RFQS = (
    '<div class="card">\n'
    '<div id="aviso_fila_gestor" class="callout" style="display:none;margin-bottom:14px"></div>\n'
    '<h2>Cotações (RFQs)</h2>'
)
assert jz.count(NOVO_CARD_RFQS) == 0
jz2 = jz.replace(ANCORA_CARD_RFQS, NOVO_CARD_RFQS, 1)
assert jz2 != jz
jz = jz2
L("PASSO 4 OK: box de aviso 'fila do gestor' inserido no HTML")

# ---------------------------------------------------------------------------
# PASSO 5: chamar carregarOperadoresSeletor() no load inicial
# ---------------------------------------------------------------------------
ANCORA_INIT = "document.addEventListener('keydown',function(e){if(e.key==='Escape'){['ov_dossie','ov_tpl','ov_cfg','ov_setup'].forEach(fechar)}});boot();"
assert jz.count(ANCORA_INIT) == 1, "ancora do boot() inicial nao encontrada"
NOVO_INIT = "document.addEventListener('keydown',function(e){if(e.key==='Escape'){['ov_dossie','ov_tpl','ov_cfg','ov_setup'].forEach(fechar)}});carregarOperadoresSeletor();boot();"
assert jz.count(NOVO_INIT) == 0
jz2 = jz.replace(ANCORA_INIT, NOVO_INIT, 1)
assert jz2 != jz
jz = jz2
L("PASSO 5 OK: carregarOperadoresSeletor() chamado no load inicial")

ph["jsonata"] = jz
L("Tamanho do PARSE_Page_Html: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar"
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_Page_Html"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_Page_Html")

blocos_script = re.findall(r"<script>(.*?)</script>", jz, re.S)
js_final = blocos_script[-1]
with open("_iag37_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(js_final)
r = subprocess.run(["node", "--check", "_iag37_js_extraido.js"], capture_output=True, text=True)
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
    open("_iag37_p3_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag37_p3_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ph2 = b2["PARSE_Page_Html"]["jsonata"]
ok1 = 'id="nx_eu_sou"' in ph2
ok2 = "function onChangeEuSou()" in ph2
ok3 = "function carregarOperadoresSeletor()" in ph2
L("VERIFICACAO: seletor_ok=%s onchange_ok=%s carregar_ok=%s" % (ok1, ok2, ok3))
open("_iag37_p3_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
