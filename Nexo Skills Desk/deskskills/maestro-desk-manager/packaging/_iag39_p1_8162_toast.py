"""IAG-39 (completar) - Maestro 8162 (Alcada): adiciona mensagens de
confirmacao apos aprovar/reprovar a RC, usando os titulos padronizados da
spec: "Requisicao de compras aprovada" e "Requisicao de compras reprovada"
(com o motivo). Centraliza os textos num objeto MSG unico no JS (mesmo
padrao ja usado no Maestro 8238/NEXO para rc_criada/rc_atualizada).

Mudanca aditiva dentro de PARSE_Page_Html, zero remocao de funcionalidade:
1. Objeto MSG_RC centralizado (aprovada/reprovada), inserido logo apos a
   funcao fecharModal().
2. Funcao toastMsg(texto) -- toast simples reaproveitando o padrao visual
   de .banner-erro (variante neutra/positiva), sem exigir CSS novo pesado.
3. decidir(): apos sucesso (sem errBack), mostra o toast com o titulo
   certo (aprovada/reprovada), incluindo o motivo quando for reprovacao.

Uso:
  python _iag39_p1_8162_toast.py            -> dry-run (nao grava)
  python _iag39_p1_8162_toast.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, re, subprocess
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
bkdir = os.path.join("backups", "IAG-39-P1-8162-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8162-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
ph = blocos["PARSE_Page_Html"]
jz = ph["jsonata"]
len_antes = len(jz)

# ---------------------------------------------------------------------------
# PASSO 1: objeto MSG_RC centralizado + funcao toastMsg(), inseridos logo
# apos a declaracao de fecharModal().
# ---------------------------------------------------------------------------
ANCORA_1 = "function fecharModal(){ document.getElementById('modal_overlay').classList.remove('aberto'); document.body.style.overflow=''; }"
assert jz.count(ANCORA_1) == 1, "ancora de fecharModal nao encontrada (ou nao e unica)"
NOVO_1 = (
    ANCORA_1 + "\n"
    "var MSG_RC={aprovada:'Requisi\u00e7\u00e3o de compras aprovada',reprovada:'Requisi\u00e7\u00e3o de compras reprovada'};\n"
    "function toastMsg(texto,tipo){var id='toast_'+Math.random().toString(36).slice(2);var cls=(tipo==='erro')?'banner-erro':'banner-erro';var cor=(tipo==='erro')?'':'style=\"background:var(--ok-soft);border-color:rgba(0,155,58,.3);color:#0b6b2e\"';document.body.insertAdjacentHTML('beforeend','<div class=\"'+cls+'\" '+cor+' id=\"'+id+'\" style=\"position:fixed;bottom:24px;left:50%;transform:translateX(-50%);z-index:200;max-width:90vw;box-shadow:0 10px 30px rgba(6,14,40,.18)\"><span>'+esc(texto)+'</span><button class=\"fechar\" onclick=\"document.getElementById(\\''+id+'\\').remove()\">\u00d7</button></div>');setTimeout(function(){var e=document.getElementById(id);if(e)e.remove();},4200);}"
)
assert jz.count(NOVO_1) == 0
jz2 = jz.replace(ANCORA_1, NOVO_1, 1)
assert jz2 != jz
jz = jz2
L("PASSO 1 OK: MSG_RC + toastMsg() adicionados")

# ---------------------------------------------------------------------------
# PASSO 2: decidir() -- mostra o toast certo apos sucesso (antes de
# fecharModal(), para o usuario ainda ver o contexto por um instante).
# ---------------------------------------------------------------------------
ANCORA_2 = "fecharModal();\nvar cardResultado=document.getElementById('resultado_'+chave);\nif(cardResultado) cardResultado.remove();\nrenderTabela();"
assert jz.count(ANCORA_2) == 1, "ancora de decidir() (bloco de sucesso) nao encontrada (ou nao e unica)"
NOVO_2 = (
    "var _msgTitulo=(decisao==='aprovado')?MSG_RC.aprovada:MSG_RC.reprovada;\n"
    "var _msgTexto=_msgTitulo+(decisao==='reprovado'&&motivo?(' \u2014 motivo: '+motivo):'');\n"
    "toastMsg(_msgTexto);\n"
    "fecharModal();\nvar cardResultado=document.getElementById('resultado_'+chave);\nif(cardResultado) cardResultado.remove();\nrenderTabela();"
)
assert jz.count(NOVO_2) == 0
jz2 = jz.replace(ANCORA_2, NOVO_2, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2 OK: decidir() exibe toast com titulo certo (+ motivo quando reprovado)")

ph["jsonata"] = jz
L("Tamanho do PARSE_Page_Html: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar (so editamos PARSE_Page_Html)"
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_Page_Html"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_Page_Html")

assert jz.count("var MSG_RC=") == 1
assert jz.count("function toastMsg(") == 1
assert jz.count("toastMsg(_msgTexto)") == 1
L("TRAVA_OK: elementos novos presentes exatamente 1x cada")

# valida sintaxe JS extraindo o ULTIMO bloco <script> no HTML (ha 2 no head
# alem deste; usamos re.findall e pegamos o ultimo)
blocos_script = re.findall(r"<script>(.*?)</script>", jz, re.S)
assert blocos_script, "nenhum bloco <script> encontrado no HTML"
js_final = blocos_script[-1]
with open("_iag39_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(js_final)
r = subprocess.run(["node", "--check", "_iag39_js_extraido.js"], capture_output=True, text=True)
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
    open("_iag39_p1_8162_toast.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
for tent in range(1, 26):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.4)

if not sucesso:
    L("FALHOU apos 25 tentativas. Nada foi corrompido, fluxo antigo continua no ar.")
    open("_iag39_p1_8162_toast.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ph2 = b2["PARSE_Page_Html"]["jsonata"]
ok1 = "var MSG_RC=" in ph2
ok2 = "function toastMsg(" in ph2
ok3 = "toastMsg(_msgTexto)" in ph2
L("VERIFICACAO: msg_rc_ok=%s toast_fn_ok=%s chamada_ok=%s" % (ok1, ok2, ok3))
open("_iag39_p1_8162_toast.txt", "w", encoding="utf-8").write("\n".join(log))
