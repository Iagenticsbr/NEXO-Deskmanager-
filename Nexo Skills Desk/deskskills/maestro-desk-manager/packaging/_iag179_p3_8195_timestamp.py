"""IAG-179 (Maestro 8195 - RFQ Agent): completa o botao Atualizar que ja
existia na topbar (acao boot(), ja chama a API via fetch -- confirmado que
JA satisfaz 'sem reload' para a listagem/kanban de RFQs), adicionando:
1. Timestamp "Atualizado as HH:MM:SS" ao lado do botao da topbar.
2. Botao de Atualizar DENTRO do dossie aberto (modal), que recarrega so os
   dados daquela RFQ (Dossie) sem fechar o modal -- cobre Propostas e
   Negociacao, que vivem dentro do dossie.

Mudancas aditivas dentro de PARSE_Page_Html, zero remocao.

Uso:
  python _iag179_p3_8195_timestamp.py            -> dry-run (nao grava)
  python _iag179_p3_8195_timestamp.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, re, subprocess, http.client
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"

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
bkdir = os.path.join("backups", "IAG-179-P3-8195-%s" % ts)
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
# PASSO 1: timestamp na topbar, ao lado do botao Atualizar ja existente
# ---------------------------------------------------------------------------
ANCORA_TOPBAR = '<button class="btn sec mini" onclick="boot()">Atualizar</button>'
assert jz.count(ANCORA_TOPBAR) == 1, "botao Atualizar da topbar nao encontrado (ou nao e unico)"
NOVO_TOPBAR = (
    ANCORA_TOPBAR +
    '<span id="topbar_ultima_atualizacao" style="font-size:11.5px;color:var(--faint);margin-left:4px"></span>'
)
assert jz.count(NOVO_TOPBAR) == 0
jz2 = jz.replace(ANCORA_TOPBAR, NOVO_TOPBAR, 1)
assert jz2 != jz
jz = jz2
L("PASSO 1 OK: span de timestamp inserido ao lado do botao Atualizar da topbar")

# ---------------------------------------------------------------------------
# PASSO 2: boot() atualiza o timestamp apos recarregar os dados
# ---------------------------------------------------------------------------
ANCORA_BOOT = "async function boot(){el('lista_rfqs').innerHTML='<div class=\"spin\">Carregando cotações…</div>';var d=await api(W95,{acao:'Listar'});if(d.ok!=='S'){el('lista_rfqs').innerHTML='<div class=\"empty\">Erro ao carregar: '+esc(d.erro||'')+'</div>';return}D=JSON.parse(d.dados_json);"
assert jz.count(ANCORA_BOOT) == 1, "ancora de boot() nao encontrada (ou nao e unica)"
NOVO_BOOT = (
    ANCORA_BOOT +
    "marcarTopbarAtualizado();"
)
assert jz.count(NOVO_BOOT) == 0
jz2 = jz.replace(ANCORA_BOOT, NOVO_BOOT, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2 OK: boot() marca o timestamp da topbar apos recarregar")

ANCORA_FUNC_ANTES_BOOT = "function chipStatus(s){"
assert jz.count(ANCORA_FUNC_ANTES_BOOT) == 1
NOVA_FUNC = (
    "function marcarTopbarAtualizado(){var el2=el('topbar_ultima_atualizacao');if(!el2)return;"
    "var d=new Date();var hh=String(d.getHours()).padStart(2,'0'),mm=String(d.getMinutes()).padStart(2,'0'),ss=String(d.getSeconds()).padStart(2,'0');"
    "el2.textContent='Atualizado às '+hh+':'+mm+':'+ss;}\n" + ANCORA_FUNC_ANTES_BOOT
)
jz2 = jz.replace(ANCORA_FUNC_ANTES_BOOT, NOVA_FUNC, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2b OK: funcao marcarTopbarAtualizado() adicionada")

# chamar no load inicial tambem (apos o primeiro boot())
ANCORA_INIT_FINAL = "document.addEventListener('keydown',function(e){if(e.key==='Escape'){['ov_dossie','ov_tpl','ov_cfg','ov_setup'].forEach(fechar)}});boot();"
assert jz.count(ANCORA_INIT_FINAL) == 1, "ancora do boot() inicial nao encontrada"
# nao precisa mudar aqui -- boot() ja chama marcarTopbarAtualizado() internamente apos o passo 2

# ---------------------------------------------------------------------------
# PASSO 3: botao de Atualizar DENTRO do dossie aberto, ao lado do titulo
# ---------------------------------------------------------------------------
ANCORA_DOSSIE_HEAD = '<div class="painel-head"><div><h2 id="d_titulo"></h2><div class="meta" id="d_meta"></div></div><span class="chip blue" id="d_status"></span><button class="fechar" onclick="fechar(\'ov_dossie\')">×</button></div>'
assert jz.count(ANCORA_DOSSIE_HEAD) == 1, "cabecalho do dossie nao encontrado (ou nao e unico)"
NOVO_DOSSIE_HEAD = (
    '<div class="painel-head"><div><h2 id="d_titulo"></h2><div class="meta" id="d_meta"></div>'
    '<div style="display:flex;align-items:center;gap:8px;margin-top:4px">'
    '<button type="button" class="btn ghost mini" onclick="atualizarDossie()">Atualizar</button>'
    '<span id="dossie_ultima_atualizacao" style="font-size:11px;color:var(--faint)"></span>'
    '</div></div><span class="chip blue" id="d_status"></span><button class="fechar" onclick="fechar(\'ov_dossie\')">×</button></div>'
)
assert jz.count(NOVO_DOSSIE_HEAD) == 0
jz2 = jz.replace(ANCORA_DOSSIE_HEAD, NOVO_DOSSIE_HEAD, 1)
assert jz2 != jz
jz = jz2
L("PASSO 3 OK: botao 'Atualizar' + timestamp inseridos no cabecalho do dossie")

# ---------------------------------------------------------------------------
# PASSO 4: funcao atualizarDossie() -- recarrega o Dossie da RFQ aberta sem
# fechar o modal (reaproveita abrirDossie, que ja busca via fetch e
# rerenderiza; so precisamos marcar o timestamp depois)
# ---------------------------------------------------------------------------
ANCORA_ABRIRDOSSIE = "async function abrirDossie(rfq){abrir('ov_dossie');MAPA=null;SUGS=[];el('d_titulo').textContent=rfq;el('d_meta').innerHTML='';el('d_status').textContent='…';['resumo','forn','prop','oc','hist'].forEach(function(t){el('tb_'+t).innerHTML='<div class=\"spin\">Carregando…</div>'});tab('resumo');var d=await api(W95,{acao:'Dossie',chaveRFQ:rfq});if(d.ok!=='S'){el('tb_resumo').innerHTML='<div class=\"empty\">'+esc(d.erro||'Erro')+'</div>';return}DOS=JSON.parse(d.dossie_json);renderDossie();}"
assert jz.count(ANCORA_ABRIRDOSSIE) == 1, "ancora de abrirDossie nao encontrada (ou nao e unica)"
NOVO_ABRIRDOSSIE = (
    "async function abrirDossie(rfq){abrir('ov_dossie');MAPA=null;SUGS=[];el('d_titulo').textContent=rfq;el('d_meta').innerHTML='';el('d_status').textContent='…';['resumo','forn','prop','oc','hist'].forEach(function(t){el('tb_'+t).innerHTML='<div class=\"spin\">Carregando…</div>'});tab('resumo');var d=await api(W95,{acao:'Dossie',chaveRFQ:rfq});if(d.ok!=='S'){el('tb_resumo').innerHTML='<div class=\"empty\">'+esc(d.erro||'Erro')+'</div>';return}DOS=JSON.parse(d.dossie_json);renderDossie();marcarDossieAtualizado();}\n"
    "function marcarDossieAtualizado(){var el2=el('dossie_ultima_atualizacao');if(!el2)return;"
    "var d=new Date();var hh=String(d.getHours()).padStart(2,'0'),mm=String(d.getMinutes()).padStart(2,'0'),ss=String(d.getSeconds()).padStart(2,'0');"
    "el2.textContent='Atualizado às '+hh+':'+mm+':'+ss;}\n"
    "async function atualizarDossie(){if(!DOS||!DOS.rfq||!DOS.rfq.rfq)return;await abrirDossie(DOS.rfq.rfq);}"
)
assert jz.count(NOVO_ABRIRDOSSIE) == 0
jz2 = jz.replace(ANCORA_ABRIRDOSSIE, NOVO_ABRIRDOSSIE, 1)
assert jz2 != jz
jz = jz2
L("PASSO 4 OK: funcoes marcarDossieAtualizado()/atualizarDossie() adicionadas (reaproveita abrirDossie)")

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
with open("_iag179_8195_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(js_final)
r = subprocess.run(["node", "--check", "_iag179_8195_js_extraido.js"], capture_output=True, text=True)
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
    open("_iag179_p3_8195_timestamp.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
MAX_TENTATIVAS = 60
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
    open("_iag179_p3_8195_timestamp.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ph2 = b2["PARSE_Page_Html"]["jsonata"]
ok1 = "function marcarTopbarAtualizado()" in ph2
ok2 = "function atualizarDossie()" in ph2
ok3 = 'id="dossie_ultima_atualizacao"' in ph2
L("VERIFICACAO: topbar_fn_ok=%s dossie_fn_ok=%s dossie_span_ok=%s" % (ok1, ok2, ok3))
open("_iag179_p3_8195_timestamp.txt", "w", encoding="utf-8").write("\n".join(log))
