"""IAG-179 (Maestro 8162 - Alcada/Aprovacao): adiciona botao 'Atualizar' que
recarrega os dados via fetch (sem reload da pagina), com horario da ultima
atualizacao visivel.

Problema real encontrado (raiz do bug mencionado na spec, "elementos HTML
nao carregaram e exigiram recarregar a pagina"): carregarChamados() lia
{{HTTP_Lista_Registros.RESPONSE_BODY}}, um valor injetado ESTATICAMENTE no
HTML no momento da renderizacao do template (nao e uma chamada AJAX) --
ou seja, nao havia NENHUMA forma de atualizar os dados sem reload completo
da pagina.

Correcao (aditiva, zero remocao):
1. Backend: nova acao 'ListarRegistros' (CASE_ListarRegistros/
   PARSE_ListarRegistros), que roda a MESMA query ja usada por
   HTTP_Lista_Registros (TablesMaestro1/lista, Pesquisa vazia, Ativo=1) e
   devolve so o JSON (sem precisar renderizar o HTML inteiro de novo).
2. Front: botao 'Atualizar' no card-head, ao lado do contador de
   registros; funcao atualizarDados() que chama a nova acao via fetch,
   repopula DADOS e rerenderiza (popularFiltros + renderTabela), sem
   recarregar a pagina. Mostra "Atualizado as HH:MM:SS" ao lado do botao.

Uso:
  python _iag179_p1_8162_atualizar.py            -> dry-run (nao grava)
  python _iag179_p1_8162_atualizar.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, re, subprocess, http.client
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8162"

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
bkdir = os.path.join("backups", "IAG-179-P1-8162-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8162-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

# ---------------------------------------------------------------------------
# PASSO 1: nova acao ListarRegistros (backend), filha de TRUE_Existe_Tipo_de_Acao
# ---------------------------------------------------------------------------
NOME_CASE = "CASE_ListarRegistros"
NOME_PARSE = "PARSE_ListarRegistros"
JSONATA_PARSE = '''#python,resultado!
def logica(memoria):
 import requests
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "root": []}
 try:
  r = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  out["root"] = (r.json() or {}).get("root") or []
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
'''
if NOME_PARSE not in blocos:
    fluxo["config"].append({"name": NOME_CASE, "statement": '{{BEGIN_init.acao}}="ListarRegistros"'})
    fluxo["config"].append({"name": NOME_PARSE, "jsonata": JSONATA_PARSE,
        "response_model": {"ok": "", "erro": "", "root": []}})
    L("Blocos '%s'/'%s' adicionados ao config" % (NOME_CASE, NOME_PARSE))
else:
    L("Bloco '%s' ja existe -- pulando criacao" % NOME_PARSE)

blocos = {b["name"]: b for b in fluxo["config"]}
tree_itens = fluxo["tree"].split(";")
caminho_http_registros = next((x for x in tree_itens if x.endswith(".HTTP_Registros_RC")), None)
assert caminho_http_registros, "nao encontrei o caminho de HTTP_Registros_RC na tree"
novo_caminho_case = caminho_http_registros + "." + NOME_CASE
novo_caminho_parse = novo_caminho_case + "." + NOME_PARSE
mudou_tree = False
if novo_caminho_case not in tree_itens:
    fluxo["tree"] += ";" + novo_caminho_case
    mudou_tree = True
if novo_caminho_parse not in fluxo["tree"].split(";"):
    fluxo["tree"] += ";" + novo_caminho_parse
    mudou_tree = True
L("Tree atualizada com CASE/PARSE de ListarRegistros (filho de HTTP_Registros_RC, igual aos demais CASE_)" if mudou_tree else "Tree ja continha os caminhos novos")

# ---------------------------------------------------------------------------
# PASSO 2: front-end -- botao Atualizar + timestamp + atualizarDados()
# ---------------------------------------------------------------------------
ph = blocos["PARSE_Page_Html"]
jz = ph["jsonata"]
len_antes = len(jz)

ANCORA_HEAD = '<div class="card-head">\n<h2>Requisições abertas</h2>\n<span class="count" id="count_reqs"></span>\n</div>'
assert jz.count(ANCORA_HEAD) == 1, "ancora do card-head nao encontrada (ou nao e unica)"
NOVO_HEAD = (
    '<div class="card-head">\n<h2>Requisições abertas</h2>\n'
    '<span style="display:flex;align-items:center;gap:10px">'
    '<span class="count" id="count_reqs"></span>'
    '<span class="count" id="ultima_atualizacao" style="color:var(--faint)"></span>'
    '<button class="sec" id="btn_atualizar" style="padding:7px 14px;font-size:12.5px" onclick="atualizarDados()">Atualizar</button>'
    '</span>\n</div>'
)
assert jz.count(NOVO_HEAD) == 0
jz2 = jz.replace(ANCORA_HEAD, NOVO_HEAD, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2a OK: botao 'Atualizar' + timestamp inseridos no card-head")

ANCORA_CARREGAR = (
    "function carregarChamados(){\n"
    "try{\n"
    "var raw={{HTTP_Lista_Registros.RESPONSE_BODY}};\n"
    "var parsed=(typeof raw==='string')?JSON.parse(raw):raw;\n"
    "DADOS=parsed.root||(Array.isArray(parsed)?parsed:[parsed]);\n"
    "}catch(e){ DADOS=[]; }\n"
    "popularFiltros();\n"
    "renderTabela();\n"
    "}"
)
assert jz.count(ANCORA_CARREGAR) == 1, "ancora de carregarChamados nao encontrada (ou nao e unica)"
NOVO_CARREGAR = (
    ANCORA_CARREGAR + "\n"
    "function marcarAtualizado(){var el=document.getElementById('ultima_atualizacao');if(!el)return;"
    "var d=new Date();var hh=String(d.getHours()).padStart(2,'0'),mm=String(d.getMinutes()).padStart(2,'0'),ss=String(d.getSeconds()).padStart(2,'0');"
    "el.textContent='Atualizado as '+hh+':'+mm+':'+ss;}\n"
    "async function atualizarDados(){var btn=document.getElementById('btn_atualizar');if(!btn)return;"
    "btn.disabled=true;var txtOriginal=btn.textContent;btn.textContent='Atualizando\u2026';"
    "try{"
    "var resp=await fetch(MAESTRO_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'ListarRegistros'})});"
    "var data=await resp.json().catch(function(){return {}});"
    "if(data&&data.ok==='S'){DADOS=data.root||[];popularFiltros();renderTabela();marcarAtualizado();}"
    "else{mostrarErro(document.getElementById('resultados'),(data&&data.erro)?('Falha ao atualizar: '+data.erro):'Falha ao atualizar os dados.');}"
    "}catch(e){mostrarErro(document.getElementById('resultados'),'Erro ao atualizar: '+e.message);}"
    "btn.disabled=false;btn.textContent=txtOriginal;"
    "}"
)
assert jz.count(NOVO_CARREGAR) == 0
jz2 = jz.replace(ANCORA_CARREGAR, NOVO_CARREGAR, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2b OK: funcoes marcarAtualizado()/atualizarDados() adicionadas")

ANCORA_BOOT = "carregarChamados();\n</script>"
assert jz.count(ANCORA_BOOT) == 1, "ancora da chamada inicial carregarChamados() nao encontrada"
NOVO_BOOT = "carregarChamados();\nmarcarAtualizado();\n</script>"
assert jz.count(NOVO_BOOT) == 0
jz2 = jz.replace(ANCORA_BOOT, NOVO_BOOT, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2c OK: timestamp inicial marcado no load da pagina")

ph["jsonata"] = jz
L("Tamanho do PARSE_Page_Html: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois), "algum bloco original desapareceu!"
L("TRAVA_OK: todos os %d blocos originais continuam presentes (total agora: %d)" % (len(sig_blocos_antes), len(nomes_depois)))

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
esperado = {NOME_CASE, NOME_PARSE, "PARSE_Page_Html"}
extras = set(difs) - esperado
assert not extras, "blocos alterados inesperados (fora do escopo): %s" % extras
L("TRAVA_OK: blocos alterados/adicionados -> %s (dentro do escopo esperado)" % sorted(difs))

ast_mod = __import__("ast")
ast_mod.parse(JSONATA_PARSE.split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe Python de PARSE_ListarRegistros valida (ast.parse)")

blocos_script = re.findall(r"<script>(.*?)</script>", jz, re.S)
js_final = blocos_script[-1]
with open("_iag179_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(js_final)
r = subprocess.run(["node", "--check", "_iag179_js_extraido.js"], capture_output=True, text=True)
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
    open("_iag179_p1_8162_atualizar.txt", "w", encoding="utf-8").write("\n".join(log))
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
    L("FALHOU apos %d tentativas. Nada foi corrompido, fluxo antigo continua no ar." % MAX_TENTATIVAS)
    open("_iag179_p1_8162_atualizar.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = NOME_PARSE in b2
ok2 = "function atualizarDados()" in b2["PARSE_Page_Html"]["jsonata"]
ok3 = 'id="btn_atualizar"' in b2["PARSE_Page_Html"]["jsonata"]
L("VERIFICACAO: backend_ok=%s funcao_front_ok=%s botao_ok=%s | blocos totais depois=%d" % (ok1, ok2, ok3, len(f2["config"])))
open("_iag179_p1_8162_atualizar.txt", "w", encoding="utf-8").write("\n".join(log))
