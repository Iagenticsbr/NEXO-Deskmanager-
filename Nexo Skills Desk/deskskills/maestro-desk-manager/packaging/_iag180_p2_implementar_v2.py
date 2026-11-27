"""IAG-180 fase 2 (parte B), versao DEFINITIVA - Captura de resposta por
e-mail na Timeline.

Correcao de arquitetura vs. a v1 (revertida): o proprio no do IF
(FALSE_Existe_Tipo_de_Acao) e tratado pela plataforma como um "return"
estatico e NAO executa Python de verdade, mesmo com a diretiva
#python,resultado! (confirmado por teste: um bloco Python escrito ali nunca
roda o corpo, so devolve o 'return' fixo). A solucao correta e ADICIONAR um
bloco novo como FILHO de FALSE_Existe_Tipo_de_Acao na arvore (nao substituir
o proprio no do IF) -- confirmado funcionando em teste isolado.

Mudancas (aditivas, sem tocar em nenhum ramo/CASE existente):
1. BEGIN_init.response_model ganha 4 campos novos (from/to/subject/body),
   hoje ausentes -> chegam vazios em qualquer payload que nao os enviar
   (nenhum caller existente e afetado).
2. FALSE_Existe_Tipo_de_Acao permanece EXATAMENTE como estava originalmente
   (return estatico {"msg":..., "pass":true}) -- zero mudanca de
   comportamento para chamadas sem 'from' (o caso de hoje).
3. Novo bloco PARSE_EmailEntrada, filho de FALSE_Existe_Tipo_de_Acao na
   arvore: so faz algo se BEGIN_init.from existir; extrai a chave da RFQ do
   assunto (marcador "[rfq-<CHAVE>]") ou, na falta, casa pelo e-mail do
   fornecedor em RFQ_Fornecedores; grava Campo29="resposta" na Timeline.
4. PARSE_EnviarNegociacao (negociacao por e-mail) passa a: (a) prefixar o
   assunto com "[rfq-<CHAVE>]"; (b) expor "replyTo" (TokenEmail do 8495) no
   out. HTTP_Email_Negociacao ganha o header reply-to correspondente.
   (Confirmado que isso NAO estava presente no fluxo real antes desta
   sessao, apesar de uma tentativa anterior documentada em outra sessao.)

Uso:
  python _iag180_p2_implementar_v2.py            -> dry-run (nao grava)
  python _iag180_p2_implementar_v2.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8495"
TOKEN_EMAIL = "iagentics.8495.EHY65WzBa5iMJRY@desk.ms"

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
bkdir = os.path.join("backups", "IAG-180-P2-V2-8495-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8495-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

# ---------------------------------------------------------------------------
# PASSO 1: BEGIN_init ganha 4 campos novos no response_model (aditivo)
# ---------------------------------------------------------------------------
bi = blocos["BEGIN_init"]
for campo in ["from", "to", "subject", "body"]:
    if campo not in bi["response_model"]:
        bi["response_model"][campo] = ""
L("BEGIN_init.response_model OK (%d campos)" % len(bi["response_model"]))

# ---------------------------------------------------------------------------
# PASSO 2: FALSE_Existe_Tipo_de_Acao garantido no formato ORIGINAL (return
# estatico) -- caso a v1 revertida tenha deixado outra coisa gravada.
# ---------------------------------------------------------------------------
ORIGINAL_FALSE = {"name": "FALSE_Existe_Tipo_de_Acao", "return": {"msg": "backend RFQ Operacoes - use o MiniApp comprAI", "pass": True}}
blocos["FALSE_Existe_Tipo_de_Acao"].clear()
blocos["FALSE_Existe_Tipo_de_Acao"].update(ORIGINAL_FALSE)
L("FALSE_Existe_Tipo_de_Acao confirmado no formato original (return estatico)")

# ---------------------------------------------------------------------------
# PASSO 3: novo bloco PARSE_EmailEntrada (Python de verdade, filho de FALSE_)
# ---------------------------------------------------------------------------
NOVO_BLOCO_NOME = "PARSE_EmailEntrada"
NOVO_JSONATA = '''#python,resultado!
def logica(memoria):
 import re, requests, datetime
 b = memoria.get("BEGIN_init", {})
 de_ = str(b.get("from", "") or "")
 assunto = str(b.get("subject", "") or "")
 corpo = str(b.get("body", "") or "")
 out = {"ok": "N", "vinculado": "N"}
 if not de_:
  return out
 out["ok"] = "S"
 try:
  H = {"Authorization": memoria.get("PARSE_Authorization", {}).get("Authorization", ""), "Content-Type": "application/json"}
  m = re.search(r"\\[rfq-([A-Za-z0-9\\-]+)\\]", assunto)
  chave_rfq = m.group(1) if m else ""
  chave_forn = ""
  if not chave_rfq:
   r = requests.post("https://api.desk.ms/TablesMaestro6/lista", headers=H, json={"Pesquisa": de_, "Ativo": "1"}, timeout=20)
   linhas = (r.json() or {}).get("root", []) or []
   de_low = de_.strip().lower()
   for linha in linhas:
    if str(linha.get("Campo32", "")).strip().lower() == de_low:
     chave_rfq = str(linha.get("Campo26", ""))
     chave_forn = str(linha.get("Chave", ""))
     break
  if chave_rfq:
   requests.put("https://api.desk.ms/TablesMaestro10", headers=H, json={"TTableMaestro": {"Chave": "",
    "Campo26": chave_rfq, "Campo27": chave_forn, "Campo28": de_,
    "Campo29": "resposta", "Campo30": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "Campo31": ("Resposta recebida de " + de_ + ": " + corpo)[:2000]}}, timeout=30)
   out["vinculado"] = "S"
   out["rfq"] = chave_rfq
 except Exception:
  pass
 return out
resultado = logica(memoria)
'''
if NOVO_BLOCO_NOME not in blocos:
    fluxo["config"].append({"name": NOVO_BLOCO_NOME, "jsonata": NOVO_JSONATA})
    L("Bloco novo '%s' adicionado ao config" % NOVO_BLOCO_NOME)
else:
    alvo_bloco = next(b for b in fluxo["config"] if b["name"] == NOVO_BLOCO_NOME)
    if alvo_bloco.get("jsonata") != NOVO_JSONATA:
        alvo_bloco.clear()
        alvo_bloco.update({"name": NOVO_BLOCO_NOME, "jsonata": NOVO_JSONATA})
        L("Bloco '%s' existia (versao de diagnostico) -> substituido pela versao definitiva" % NOVO_BLOCO_NOME)
    else:
        L("Bloco '%s' ja estava na versao definitiva (nada a fazer)" % NOVO_BLOCO_NOME)

# adiciona a arvore como filho de FALSE_Existe_Tipo_de_Acao (se ainda nao estiver)
tree_itens = fluxo["tree"].split(";")
caminho_false = next((x for x in tree_itens if x.endswith(".FALSE_Existe_Tipo_de_Acao")), None)
assert caminho_false, "nao encontrei o caminho de FALSE_Existe_Tipo_de_Acao na tree"
novo_caminho = caminho_false + "." + NOVO_BLOCO_NOME
if novo_caminho not in tree_itens:
    fluxo["tree"] = fluxo["tree"] + ";" + novo_caminho
    L("Tree atualizada com: %s" % novo_caminho)
else:
    L("Caminho na tree ja existia (nada a adicionar)")

# ---------------------------------------------------------------------------
# PASSO 4: PARSE_EnviarNegociacao + HTTP_Email_Negociacao (reply-to / marcador)
# ---------------------------------------------------------------------------
pen = blocos["PARSE_EnviarNegociacao"]
ANC = 'out.update({"ok": "S", "destino": destino, "assunto": assunto_in, "corpo": corpo, "rfq": rfq, "convite": ck,'
NEW = ('assunto_in = ("[rfq-" + rfq + "] " + assunto_in) if rfq else assunto_in\n'
       '  out.update({"ok": "S", "destino": destino, "assunto": assunto_in, "corpo": corpo, "rfq": rfq, "convite": ck,'
       ' "replyTo": "%s",' % TOKEN_EMAIL)
if ANC in pen["jsonata"]:
    assert pen["jsonata"].count(ANC) == 1
    pen["jsonata"] = pen["jsonata"].replace(ANC, NEW)
    L("PARSE_EnviarNegociacao: assunto '[rfq-CHAVE]' + replyTo no out")
elif '"replyTo": "%s"' % TOKEN_EMAIL in pen["jsonata"]:
    L("PARSE_EnviarNegociacao: replyTo ja presente (nada a fazer)")
else:
    raise AssertionError("ancora do 'out.update' nao encontrada em PARSE_EnviarNegociacao")

hb = blocos["HTTP_Email_Negociacao"]
if "reply-to" not in hb["request"]:
    hb["request"]["reply-to"] = [{"email": "{{PARSE_EnviarNegociacao.replyTo}}"}]
    L("HTTP_Email_Negociacao: reply-to adicionado")
else:
    L("HTTP_Email_Negociacao: reply-to ja presente (nada a fazer)")

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois[:len(sig_blocos_antes)] == sig_blocos_antes[:len(nomes_depois)] or set(sig_blocos_antes) <= set(nomes_depois), "blocos originais foram removidos!"
assert set(sig_blocos_antes) <= set(nomes_depois), "algum bloco original desapareceu!"
L("TRAVA_OK: todos os %d blocos originais continuam presentes (total agora: %d)" % (len(sig_blocos_antes), len(nomes_depois)))

difs = []
by_name_orig = {b["name"]: b for b in orig["config"]}
for b in fluxo["config"]:
    ob = by_name_orig.get(b["name"])
    if ob is None or ob != b:
        difs.append(b["name"])
esperado = {"BEGIN_init", "PARSE_EnviarNegociacao", "HTTP_Email_Negociacao", NOVO_BLOCO_NOME}
faltando = esperado - set(difs)
extras = set(difs) - esperado
assert not extras, "blocos alterados inesperados (fora do escopo): %s" % extras
L("TRAVA_OK: blocos alterados/adicionados -> %s (dentro do escopo esperado)" % sorted(difs))
if faltando:
    L("Obs: os seguintes ja estavam no formato desejado (nenhuma mudanca necessaria): %s" % sorted(faltando))

codigo_novo = next(b for b in fluxo["config"] if b["name"] == NOVO_BLOCO_NOME)["jsonata"]
ast.parse(codigo_novo.split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe do bloco Python novo valida (ast.parse)")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag180_p2_implementar_v2.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag180_p2_implementar_v2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "from" in b2["BEGIN_init"]["response_model"]
ok2 = NOVO_BLOCO_NOME in b2
ok3 = '"[rfq-" + rfq' in b2["PARSE_EnviarNegociacao"]["jsonata"]
ok4 = "reply-to" in b2["HTTP_Email_Negociacao"]["request"]
ok5 = b2["FALSE_Existe_Tipo_de_Acao"] == ORIGINAL_FALSE
L("VERIFICACAO: response_model_ok=%s bloco_novo_ok=%s marcador_ok=%s replyto_ok=%s false_intacto_ok=%s" % (ok1, ok2, ok3, ok4, ok5))
L("Blocos totais depois: %d" % len(f2["config"]))
open("_iag180_p2_implementar_v2.txt", "w", encoding="utf-8").write("\n".join(log))
