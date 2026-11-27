"""IAG-29 - remover campo 'Numero de cotacoes' da abertura da RC e tornar
'Justificativa' opcional, no Maestro 8238 (NEXO).

Mudancas (aditivas no sentido de nao tocar em mais nada, mas removem 2
elementos pedidos pela spec):
1. Front (template HTML comprimido via LZSS, mesma tecnica do deploy do
   IAG-39): remove o <div> inteiro do campo numero_cotacoes; remove
   `required` e troca `class="req"` por `class=""` no label de justificativa.
2. Back (bloco PARSE_App, Python): remove `not just` da condicao de
   validacao obrigatoria da abertura da RC (linha com urg/need/cc/just).
   `numcot` continua sendo lido com fallback "0" (ja existia, nao muda) --
   funciona normalmente mesmo com o campo removido do form (chega vazio no
   payload, cai no fallback).
3. NAO toca na validacao de justificativa do fluxo de CADASTRO DE FORNECEDOR
   (`process_supplier`, fora do escopo da IAG-29 que e sobre abertura de RC).

Uso:
  python _iag29_p1_remover_campo.py            -> dry-run (nao grava)
  python _iag29_p1_remover_campo.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV
from _lzss import compress, decode_template

APPLY = "--apply" in sys.argv
CHAVE = "8238"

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
bkdir = os.path.join("backups", "IAG-29-P1-8238-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8238-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

# ---------------------------------------------------------------------------
# PASSO 1: template HTML -- remover campo numero_cotacoes + tornar
# justificativa opcional
# ---------------------------------------------------------------------------
consts = fluxo.get("constants", [])
const_tpl = next((c for c in consts if c.get("key") == "CST_FORM_TEMPLATE_LZSS"), None)
assert const_tpl, "constante CST_FORM_TEMPLATE_LZSS nao encontrada"
html_vivo = decode_template(const_tpl["value"])

ANCORA_NUMCOT = '<div class="non-supplier field"><label for="numero_cotacoes">N\u00famero de cota\u00e7\u00f5es</label><input id="numero_cotacoes" name="numero_cotacoes" type="text" inputmode="numeric" data-mask="integer" maxlength="3" value="0"></div>'
assert html_vivo.count(ANCORA_NUMCOT) == 1, "campo numero_cotacoes nao encontrado (ou nao e unico) no HTML vivo"
html2 = html_vivo.replace(ANCORA_NUMCOT, "", 1)
assert html2 != html_vivo
L("PASSO 1a OK: campo 'Numero de cotacoes' removido do HTML")

ANCORA_JUST = '<label class="req" for="justificativa">Justificativa de neg\u00f3cio</label><textarea id="justificativa" name="justificativa" maxlength="3000" required placeholder="Explique por que esta solicita\u00e7\u00e3o \u00e9 necess\u00e1ria."></textarea>'
assert html2.count(ANCORA_JUST) == 1, "campo justificativa (versao obrigatoria) nao encontrado (ou nao e unico)"
NOVO_JUST = '<label for="justificativa">Justificativa de neg\u00f3cio (opcional)</label><textarea id="justificativa" name="justificativa" maxlength="3000" placeholder="Explique por que esta solicita\u00e7\u00e3o \u00e9 necess\u00e1ria."></textarea>'
html3 = html2.replace(ANCORA_JUST, NOVO_JUST, 1)
assert html3 != html2
L("PASSO 1b OK: campo 'Justificativa' tornado opcional no HTML (sem required, label atualizado)")

novo_b64 = compress(html3)
assert decode_template(novo_b64) == html3, "round-trip LZSS do novo template falhou"
const_tpl["value"] = novo_b64
L("TEMPLATE_NOVO_B64 len=%d (era %d)" % (len(novo_b64), len(const_tpl["value"]) if False else 0))

# ---------------------------------------------------------------------------
# PASSO 2: back-end -- PARSE_App, remover 'not just' da validacao
# obrigatoria da ABERTURA DE RC (nao tocar na de cadastro de fornecedor)
# ---------------------------------------------------------------------------
pa = blocos["PARSE_App"]
jz = pa["jsonata"]
len_antes = len(jz)

ANCORA_VAL = 'if urg not in ("baixa", "media", "alta", "critica") or not need or not cc or not just:\n                raise ValueError("Preencha urg\u00eancia, data de necessidade, centro de custo e justificativa")'
assert jz.count(ANCORA_VAL) == 1, "ancora da validacao obrigatoria nao encontrada (ou nao e unica)"
NOVO_VAL = 'if urg not in ("baixa", "media", "alta", "critica") or not need or not cc:\n                raise ValueError("Preencha urg\u00eancia, data de necessidade e centro de custo")'
jz2 = jz.replace(ANCORA_VAL, NOVO_VAL, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2 OK: validacao obrigatoria da abertura de RC nao exige mais justificativa (cadastro de fornecedor nao foi tocado)")

pa["jsonata"] = jz
L("Tamanho do PARSE_App: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar"
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert set(difs) == {"PARSE_App"}, "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco de config alterado foi PARSE_App (constante do template tambem mudou, controlado separadamente)")

consts_orig = {c["key"]: c.get("value") for c in orig.get("constants", [])}
consts_novo = {c["key"]: c.get("value") for c in fluxo.get("constants", [])}
mudadas = [k for k in consts_novo if consts_novo[k] != consts_orig.get(k)]
assert mudadas == ["CST_FORM_TEMPLATE_LZSS"], "constantes alteradas inesperadas: %s" % mudadas
L("TRAVA_OK: unica constante alterada foi CST_FORM_TEMPLATE_LZSS")

assert "numero_cotacoes" not in html3
assert 'required placeholder="Explique por que esta solicita\u00e7\u00e3o' not in html3
assert ANCORA_VAL not in jz
assert NOVO_VAL in jz
# a validacao de 'not sn or not cnpj or not ct or not just' do CADASTRO DE
# FORNECEDOR (fora do escopo da IAG-29) deve continuar intacta
assert 'if not sn or not cnpj or not ct or not just: raise ValueError("Raz\u00e3o social, CNPJ, contato e justificativa s\u00e3o obrigat\u00f3rios")' in jz
L("TRAVA_OK: campo removido do HTML, required removido, validacao da RC trocada (cadastro de fornecedor intacto)")

# ast.parse no corpo Python do PARSE_App (prefixo #python,response!\n)
ast.parse(jz.split("#python,response!\n", 1)[1])
L("TRAVA_OK: sintaxe Python de PARSE_App valida (ast.parse)")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag29_p1_remover_campo.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

import http.client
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
    L("FALHOU apos 25 tentativas. Nada foi corrompido, fluxo antigo continua no ar.")
    open("_iag29_p1_remover_campo.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
consts2 = {c["key"]: c.get("value", "") for c in f2.get("constants", [])}
html_gravado = decode_template(consts2.get("CST_FORM_TEMPLATE_LZSS", ""))
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "numero_cotacoes" not in html_gravado
ok2 = 'required placeholder="Explique por que esta solicita\u00e7\u00e3o' not in html_gravado
ok3 = NOVO_VAL in b2["PARSE_App"]["jsonata"] and ANCORA_VAL not in b2["PARSE_App"]["jsonata"]
L("VERIFICACAO: campo_removido_ok=%s justificativa_opcional_ok=%s backend_ok=%s" % (ok1, ok2, ok3))
open("_iag29_p1_remover_campo.txt", "w", encoding="utf-8").write("\n".join(log))
