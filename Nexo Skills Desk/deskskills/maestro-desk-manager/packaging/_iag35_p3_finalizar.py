"""IAG-35 - Parte 3: CSS novo + correcao de rolagem/alinhamento em 1366px,
e finalizacao (validacao JS + gravacao real).

Uso: python _iag35_p3_finalizar.py [--apply]
"""
import json, base64, urllib.parse, time, sys, urllib.error, http.client, re, subprocess, pickle
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8162"

log = []
def L(m):
    log.append(m)
    print(m)

with open("_iag35_fluxo_parcial2.pkl", "rb") as f:
    fluxo = pickle.load(f)
with open("_iag35_fluxo_orig.pkl", "rb") as f:
    orig = pickle.load(f)
with open("_iag35_sig_blocos.pkl", "rb") as f:
    sig_blocos_antes = pickle.load(f)

blocos = {b["name"]: b for b in fluxo["config"]}
ph = blocos["PARSE_Page_Html"]
html = ph["jsonata"]
len_antes = len(html)

ANCORA_CSS_LARGURAS = ".tbl th:first-child{width:34px}.tbl th:last-child{width:118px}.tbl th:nth-child(2){width:15%}.tbl th:nth-child(3){width:17%}.tbl th:nth-child(4){width:6%}.tbl th:nth-child(5){width:10%}.tbl th:nth-child(6){width:11%}.tbl th:nth-child(7){width:10%}.tbl th:nth-child(8){width:11%}.tbl th:nth-child(9){width:9%}"
assert html.count(ANCORA_CSS_LARGURAS) == 1, "ancora de larguras CSS nao encontrada (ou nao e unica)"
NOVO_CSS_LARGURAS = (
    ".tbl th:first-child{width:11%}.tbl th:last-child{width:13%}"
    ".tbl th:nth-child(2){width:16%}.tbl th:nth-child(3){width:5%}"
    ".tbl th:nth-child(4){width:8%}.tbl th:nth-child(5){width:10%}"
    ".tbl th:nth-child(6){width:10%}.tbl th:nth-child(7){width:9%}"
    ".tbl th:nth-child(8){width:8%}.tbl th:nth-child(9){width:10%}"
    ".tbl-wrap{min-width:0}"
    ".badge-mais{display:inline-block;background:var(--cinza);color:var(--muted);font-size:10.5px;font-weight:700;border-radius:99px;padding:2px 8px;margin-left:4px}"
    ".linha-expand td{background:var(--cinza);padding:10px 14px}"
    ".itens-pacote{display:flex;flex-direction:column;gap:8px}"
    ".item-pacote-row{display:flex;align-items:center;gap:12px;padding:8px 10px;background:var(--white);border:1px solid var(--line);border-radius:var(--r-sm);font-size:12.5px;flex-wrap:wrap}"
    ".item-pacote-row .chave-mini{font-weight:700;color:var(--escuro);font-size:11px}"
)
assert html.count(NOVO_CSS_LARGURAS) == 0
html2 = html.replace(ANCORA_CSS_LARGURAS, NOVO_CSS_LARGURAS, 1)
assert html2 != html
html = html2
L("PASSO 4 OK: larguras de coluna recalculadas (10 colunas) + classes novas")

ph["jsonata"] = html
L("Tamanho PARSE_Page_Html: antes=%d depois=%d" % (len_antes, len(html)))

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_Page_Html"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_Page_Html")

blocos_script = re.findall(r"<script>(.*?)</script>", html, re.S)
assert blocos_script
with open("_iag35_js_extraido.js", "w", encoding="utf-8") as f:
    f.write(blocos_script[-1])
r = subprocess.run(["node", "--check", "_iag35_js_extraido.js"], capture_output=True, text=True)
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
    open("_iag35_p3_finalizar.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

token = login()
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
    open("_iag35_p3_finalizar.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ph2 = b2["PARSE_Page_Html"]["jsonata"]
ok1 = "agruparPorPacote" in ph2
ok2 = "toggleExpand" in ph2
ok3 = "badge-mais" in ph2
L("VERIFICACAO: agrupamento_ok=%s expand_ok=%s css_ok=%s" % (ok1, ok2, ok3))
open("_iag35_p3_finalizar.txt", "w", encoding="utf-8").write("\n".join(log))
