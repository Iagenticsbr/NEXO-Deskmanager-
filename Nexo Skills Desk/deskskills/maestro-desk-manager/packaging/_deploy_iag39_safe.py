"""Deploy do IAG-39 no Maestro 8238 (NEXO) via API, COM travas de seguranca e
retry para o 413 intermitente.

Passos:
  1. login + ler Fluxo AO VIVO do 8238;
  2. backup pre-deploy (backups/IAG-39-DEPLOY-<ts>/maestro-8238.json);
  3. montar template novo comprimido a partir de _form_template.html + round-trip LZSS;
  4. substituir SOMENTE a constante CST_FORM_TEMPLATE_LZSS;
  5. TRAVAS: blocos, tree, lista de constantes e PARSE_App identicos ao vivo;
     9 placeholders presentes no HTML novo; a unica constante que muda e' o template;
  6. reencode Fluxo (Base64(urlencode(json))) e conferir contagem de '+';
  7. enviar via FluxoMConstrutor com RETRY (ate N tentativas) por causa do 413 intermitente;
  8. reler ao vivo e confirmar que a constante gravada == template novo.

Aborta ANTES de enviar se qualquer trava falhar. Nao imprime segredos.
Grava resultado em _deploy_iag39.txt.
"""
import json, urllib.parse, base64, datetime, os, time, urllib.error
from _dm_conn import login, api_post, raw_post, raw_put, HOST_ENV
from _lzss import compress, decode_template

CHAVE = "8238"
PH = ["__USER_NAME_HTML__","__USER_EMAIL_HTML__","__MAESTRO_URL_JSON__",
      "__CONTEXT_TOKEN_JSON__","__CATEGORIES_JSON__","__USER_NAME_ATTR__",
      "__USER_EMAIL_ATTR__","__CLIENT_NAME_ATTR__","__USER_COSTCENTER_ATTR__"]
MAX_TENTATIVAS = 12

log = []
def L(msg):
    log.append(msg); print(msg)

token = login()

# 1) ler ao vivo
raw = api_post(token, "/Maestro", {"Chave": CHAVE},
               extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
plus_antes = fluxo_str.count("+")
fluxo = json.loads(fluxo_str)

# assinaturas ANTES (para travas)
sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")
sig_consts = [c.get("key") for c in fluxo.get("constants", [])]
parse_app0 = next((b.get("jsonata") for b in fluxo.get("config", []) if b.get("name") == "PARSE_App"), None)

# 2) backup pre-deploy
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-39-DEPLOY-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8238.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8238.json"))

# 3) template novo + round-trip
novo_html = open("_form_template.html", encoding="utf-8").read()
for ph in PH:
    assert ph in novo_html, "placeholder ausente no template novo: %s" % ph
novo_b64 = compress(novo_html)
assert decode_template(novo_b64) == novo_html, "round-trip LZSS do novo template falhou"
L("TEMPLATE_NOVO_B64 %d  ROUNDTRIP_OK" % len(novo_b64))

# 4) substituir SOMENTE a constante do template
b64_vivo = None
alterou = 0
for c in fluxo.get("constants", []):
    if c.get("key") == "CST_FORM_TEMPLATE_LZSS":
        b64_vivo = c.get("value")
        c["value"] = novo_b64; alterou += 1
assert alterou == 1, "constante CST_FORM_TEMPLATE_LZSS nao encontrada (achei %d)" % alterou
if b64_vivo == novo_b64:
    L("NADA_A_FAZER: template ja esta na versao IAG-39")
    open("_deploy_iag39.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)
L("CONST_VIVO_B64 %d -> NOVO_B64 %d" % (len(b64_vivo or ""), len(novo_b64)))

# 5) TRAVAS de seguranca (nada mais pode ter mudado)
assert [b.get("name") for b in fluxo.get("config", [])] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
assert [c.get("key") for c in fluxo.get("constants", [])] == sig_consts, "lista de constantes mudou"
assert next((b.get("jsonata") for b in fluxo.get("config", []) if b.get("name") == "PARSE_App"), None) == parse_app0, "PARSE_App mudou"
# so a constante do template pode ter valor diferente
consts_vivo = {c["key"]: c.get("value") for c in json.loads(fluxo_str).get("constants", [])}
consts_novo = {c["key"]: c.get("value") for c in fluxo.get("constants", [])}
mudadas = [k for k in consts_novo if consts_novo[k] != consts_vivo.get(k)]
assert mudadas == ["CST_FORM_TEMPLATE_LZSS"], "constantes alteradas inesperadas: %s" % mudadas
L("TRAVAS_OK: apenas CST_FORM_TEMPLATE_LZSS mudou")

# 6) reencode Fluxo: Base64(urlencode(json)), com '+' sempre escapado como %2B
fluxo_json = json.dumps(fluxo, ensure_ascii=False)
fluxo_urlenc = urllib.parse.quote(fluxo_json, safe='')
# pitfall documentado: nenhum '+' pode ir cru no corpo (tem que virar %2B)
assert '+' not in fluxo_urlenc, "urlencode deixou '+' cru"
fluxo_b64 = base64.b64encode(fluxo_urlenc.encode("utf-8")).decode("utf-8")
# TRAVA CORRETA: o pipeline de encode e' reversivel e reproduz EXATAMENTE o fluxo
# que montamos (so a constante do template mudou). Isso garante que nada foi
# corrompido no urlencode/base64 — mais forte que contar '+'.
_roundtrip = json.loads(urllib.parse.unquote(base64.b64decode(fluxo_b64).decode("utf-8")))
assert _roundtrip == fluxo, "round-trip do encode do Fluxo divergiu (encode corrompeu algo)"
# a variacao de '+' vem so do template (esperado); os '+' estruturais sao preservados
plus_depois = fluxo_urlenc.count("%2B")
delta_plus_template = (b64_vivo or "").count("+") - novo_b64.count("+")
L("PLUS_ANTES %d PLUS_DEPOIS(%%2B) %d DELTA_TEMPLATE %d FLUXO_B64 %d ROUNDTRIP_OK" % (
    plus_antes, plus_depois, delta_plus_template, len(fluxo_b64)))

# 7) enviar com retry (413 intermitente)
dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fluxo_b64, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
enviado = False
resp_final = ""
for tentativa in range(1, MAX_TENTATIVAS + 1):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        resp_final = resp[:300]
        L("TENTATIVA %d -> 200" % tentativa)
        enviado = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tentativa, e.code))
        time.sleep(1.0 + tentativa * 0.5)  # backoff crescente
    except Exception as e:
        L("TENTATIVA %d -> ERR %s" % (tentativa, str(e)[:120]))
        time.sleep(1.0)

if not enviado:
    L("FALHOU: 413 persistente apos %d tentativas. Nada foi confirmado." % MAX_TENTATIVAS)
    open("_deploy_iag39.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

# 8) reler e confirmar
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE},
                extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
fluxo2 = json.loads(d2["TMaestro"]["Fluxo"])
gravado = next((c.get("value") for c in fluxo2.get("constants", []) if c.get("key") == "CST_FORM_TEMPLATE_LZSS"), None)
confirma = (gravado == novo_b64)
L("VERIFICACAO_POS_DEPLOY constante_gravada==novo_template: %s" % confirma)
L("RESP %s" % resp_final)
open("_deploy_iag39.txt", "w", encoding="utf-8").write("\n".join(log))
L("DEPLOY_CONCLUIDO" if confirma else "ATENCAO: gravado difere do esperado - revisar")
