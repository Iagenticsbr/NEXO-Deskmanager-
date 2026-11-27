"""IAG-180 fase 1: inserir instrucao "Para falar com o comprador, basta responder
a este e-mail." nos templates de CONVITE (8451) e NEGOCIACAO (8495).

Edita o jsonata dos blocos que montam o HTML do e-mail, via substituicao de uma
ancora unica. Idempotente: se a instrucao ja estiver presente, nao altera.
Backup pre-deploy + travas (so o bloco alvo muda) + PUT com retry (413) + verificacao.
Nao imprime segredos. Uso: python _iag180_fase1.py [--apply]
"""
import json, urllib.parse, base64, datetime, os, time, sys, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv

# bloco HTML da instrucao (visual consistente com os e-mails existentes)
INSTRUCAO = ("<p style='margin-top:16px;padding:12px 14px;background:#F7F9FE;"
             "border-radius:8px;font-size:13px;color:#333;'>Para falar com o "
             "comprador, basta responder a este e-mail.</p>")
MARCADOR = "Para falar com o comprador, basta responder a este e-mail."

# ---- alvos: (chave, bloco, ancora_original, substituicao) ----
# CONVITE (8451): inserir logo APOS o paragrafo do link e ANTES do fechamento.
CONV_ANCORA = ('"<p style=\'font-size:12px;color:#888;\'>Se o botao nao funcionar, '
               'copie e cole: " + portal_url + "</p>"\n'
               '    "</div></div></body></html>")')
CONV_NOVO   = ('"<p style=\'font-size:12px;color:#888;\'>Se o botao nao funcionar, '
               'copie e cole: " + portal_url + "</p>"\n'
               '    "' + INSTRUCAO + '"\n'
               '    "</div></div></body></html>")')

# NEGOCIACAO (8495): inserir junto com 'extras', antes do fechamento.
NEG_ANCORA = 'htmlmod.escape(nomef) + "</b>!</p><p>" + corpo_esc + "</p>" + extras + "</div></div></body></html>")'
NEG_NOVO   = ('htmlmod.escape(nomef) + "</b>!</p><p>" + corpo_esc + "</p>" + extras + "'
              + INSTRUCAO + '</div></div></body></html>")')

ALVOS = [
    ("8451", "PARSE_Provisionar_Fornecedor", CONV_ANCORA, CONV_NOVO),
    ("8495", "PARSE_EnviarNegociacao",       NEG_ANCORA,  NEG_NOVO),
]

token = login()
log = []
def L(m): log.append(m); print(m)

def ler_fluxo(chave):
    raw = api_post(token, "/Maestro", {"Chave": chave},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    return d, json.loads(d["TMaestro"]["Fluxo"]), d["TMaestro"]["Fluxo"]

def deploy(chave, bloco, ancora, novo):
    d, fluxo, fluxo_str = ler_fluxo(chave)

    # backup
    ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    bkdir = os.path.join("backups", "IAG-180-F1-%s-%s" % (chave, ts)); os.makedirs(bkdir, exist_ok=True)
    json.dump(d, open(os.path.join(bkdir, "maestro-%s.json" % chave), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    L("[%s] BACKUP %s" % (chave, os.path.join(bkdir, "maestro-%s.json" % chave)))

    # assinaturas para travas
    sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
    sig_tree = fluxo.get("tree")
    sig_consts = [c.get("key") for c in fluxo.get("constants", [])]

    b = next((x for x in fluxo.get("config", []) if x.get("name") == bloco), None)
    assert b is not None, "bloco %s nao encontrado em %s" % (bloco, chave)
    src = b.get("jsonata", "")

    if MARCADOR in src:
        L("[%s] JA CONTEM a instrucao — nada a fazer." % chave); return "SKIP"

    n = src.count(ancora)
    assert n == 1, "[%s] ancora encontrada %d vez(es) (esperado 1)" % (chave, n)
    novo_src = src.replace(ancora, novo)
    assert novo_src != src and MARCADOR in novo_src, "[%s] substituicao nao aplicou" % chave
    b["jsonata"] = novo_src

    # TRAVAS: nada estrutural mudou
    assert [x.get("name") for x in fluxo.get("config", [])] == sig_blocos, "blocos mudaram"
    assert fluxo.get("tree") == sig_tree, "tree mudou"
    assert [c.get("key") for c in fluxo.get("constants", [])] == sig_consts, "constants mudaram"
    # so o bloco alvo teve jsonata alterado
    orig = json.loads(fluxo_str)
    difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
    assert difs == [bloco], "[%s] blocos alterados inesperados: %s" % (chave, difs)
    L("[%s] TRAVAS_OK: so %s mudou" % (chave, bloco))

    # reencode + round-trip
    fj = json.dumps(fluxo, ensure_ascii=False)
    fu = urllib.parse.quote(fj, safe='')
    assert '+' not in fu, "urlencode deixou '+' cru"
    fb = base64.b64encode(fu.encode()).decode()
    assert json.loads(urllib.parse.unquote(base64.b64decode(fb).decode())) == fluxo, "round-trip encode divergiu"
    L("[%s] FLUXO_B64 %d ROUNDTRIP_OK" % (chave, len(fb)))

    if not APPLY:
        L("[%s] DRY-RUN (sem --apply): nao enviado." % chave); return "DRY"

    # enviar via PUT com retry (413 intermitente)
    dados = {"TMaestro": {"Chave": chave, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
    for t in range(1, 13):
        try:
            resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
            L("[%s] TENTATIVA %d -> 200 (resp=%s)" % (chave, t, resp[:60]))
            break
        except urllib.error.HTTPError as e:
            L("[%s] TENTATIVA %d -> HTTP-%d" % (chave, t, e.code)); time.sleep(1 + t*0.5)
    else:
        L("[%s] FALHOU: 413 persistente." % chave); return "FAIL"

    # verificacao pos-deploy
    _, fluxo2, _ = ler_fluxo(chave)
    b2 = next(x for x in fluxo2["config"] if x["name"] == bloco)
    ok = MARCADOR in b2.get("jsonata", "")
    L("[%s] VERIFICACAO_POS_DEPLOY instrucao_presente=%s" % (chave, ok))
    return "OK" if ok else "VERIFY_FAIL"

resultados = {}
for chave, bloco, ancora, novo in ALVOS:
    try:
        resultados[chave] = deploy(chave, bloco, ancora, novo)
    except AssertionError as e:
        L("[%s] ABORTADO: %s" % (chave, e)); resultados[chave] = "ABORT"
    L("")

open("_iag180_fase1.txt", "w", encoding="utf-8").write("\n".join(log))
L("RESUMO %s" % json.dumps(resultados, ensure_ascii=False))
