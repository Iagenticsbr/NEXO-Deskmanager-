"""BUG CRITICO N-itens - Correcao do PARSE_Provisionar_Fornecedor (8451,
convite de fornecedor). VERSAO CORRIGIDA (v2).

Design: chave_rfq_item = a RFQ individual recebida no payload (usada para
snapshot, igual antes). chave_rfq = codigo do PACOTE (extraido do item),
usado SO para: (a) verificacao de convite duplicado, (b) gravacao em
RFQ_Fornecedores.Campo26 (1 convite/token serve pra todos os itens do
pacote), (c) texto do e-mail (ajustado pra dizer "N itens" quando pacote
tem mais de 1).

Uso: python _bugn_p3_8451_convite_v2.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast, re
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8451"
BLOCO = "PARSE_Provisionar_Fornecedor"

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
bkdir = os.path.join("backups", "BUGN-P3v2-8451-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8451-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

b = blocos[BLOCO]
src = b["jsonata"]

MARK = "BUGN: pacote de RFQ"
if MARK in src:
    L("JA CONTEM a correcao -- restaurando do backup original para reaplicar corretamente")
    # usa o snapshot pre-correcao (v1) se ja foi aplicada por engano; senao usa o atual
    src_base = None
    for arqv in ["backups/BUGN-P3-8451-20260930T152129/maestro-8451-pre.json"]:
        if os.path.exists(arqv):
            with open(arqv, encoding="utf-8") as f:
                dd = json.load(f)
            fx = json.loads(dd["TMaestro"]["Fluxo"])
            src_base = next(x for x in fx["config"] if x["name"] == BLOCO)["jsonata"]
            break
    if src_base:
        src = src_base
    else:
        L("ERRO: nao achei backup original para restaurar base limpa. Abortando por seguranca.")
        raise SystemExit(1)

# PASSO 1: separar chave_rfq_item (usada no snapshot) de chave_rfq (pacote)
ANCORA1 = 'chave_rfq = begin.get("chaveRFQ", "")'
NOVO1 = '''chave_rfq_item = begin.get("chaveRFQ", "")
# BUGN: pacote de RFQ -- 1 convite/token serve para TODOS os itens do mesmo
# pacote (extraido do proprio codigo da RFQ, sem precisar de campo novo).
_m_pac = re.match(r"^(RFQ-.+)-(\\d{2})$", str(chave_rfq_item or ""))
chave_rfq = _m_pac.group(1) if _m_pac else chave_rfq_item
_pacote_multi_item = bool(_m_pac)'''
assert src.count(ANCORA1) == 1, "ancora1 nao encontrada (achado %d)" % src.count(ANCORA1)
src = src.replace(ANCORA1, NOVO1)

# PASSO 2: snapshot deve usar chave_rfq_item (o item especifico), nao o pacote
ANCORA2 = '''        if chave_rfq:
            _sr = requests.post("https://api.desk.ms/TablesMaestro25/lista", headers=headers_json, json={"Pesquisa": "", "Ativo": "1"})
            for _s in (_sr.json().get("root") or []):
                if str(_s.get("Campo26")) == str(chave_rfq):'''
NOVO2 = '''        if chave_rfq_item:
            _sr = requests.post("https://api.desk.ms/TablesMaestro25/lista", headers=headers_json, json={"Pesquisa": "", "Ativo": "1"})
            for _s in (_sr.json().get("root") or []):
                if str(_s.get("Campo26")) == str(chave_rfq_item):'''
assert src.count(ANCORA2) == 1, "ancora2 nao encontrada (achado %d)" % src.count(ANCORA2)
src = src.replace(ANCORA2, NOVO2)

# PASSO 3: buscar TODOS os itens do pacote para montar o texto do e-mail
ANCORA3 = 'portal_url = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8474.St5e7xQ2PvihMaMcXGsuZEWIzZwtd6ghPJjs9BSHRFUcb6zad3KyyXNl7qvRrWTA&get=true&t=" + token_acesso'
NOVO3 = '''# BUGN: monta a lista de itens do pacote para o texto do e-mail (1 linha por
# item se houver mais de 1, senao mantem o texto simples de sempre)
itens_pacote_txt = str(item)
try:
    if _pacote_multi_item:
        _r26 = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=headers_json, json={"Pesquisa": chave_rfq, "Ativo": "1"})
        _itens26 = [x for x in (_r26.json().get("root") or []) if str(x.get("Campo27", "")).startswith(chave_rfq + "-")]
        if len(_itens26) > 1:
            itens_pacote_txt = "".join("<li>" + str(x.get("Campo28", "")) + " (Qtd " + str(x.get("Campo29", "")) + ")</li>" for x in _itens26)
            itens_pacote_txt = "<ul style=\\'margin:6px 0 0 0;padding-left:18px\\'>" + itens_pacote_txt + "</ul>"
except Exception:
    pass
portal_url = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8474.St5e7xQ2PvihMaMcXGsuZEWIzZwtd6ghPJjs9BSHRFUcb6zad3KyyXNl7qvRrWTA&get=true&t=" + token_acesso'''
assert src.count(ANCORA3) == 1, "ancora3 nao encontrada (achado %d)" % src.count(ANCORA3)
src = src.replace(ANCORA3, NOVO3)

# PASSO 4: usar itens_pacote_txt no corpo do e-mail em vez de so 'item'
ANCORA4 = 'str(chave_rfq) + "</b>: <b>" + str(item) + "</b>.</p><p>Responda ate <b>" + str(prazo_resposta) + "</b>.</p>")'
NOVO4 = 'str(chave_rfq) + "</b>: <b>" + itens_pacote_txt + "</b>.</p><p>Responda ate <b>" + str(prazo_resposta) + "</b>.</p>")'
assert src.count(ANCORA4) == 1, "ancora4 nao encontrada (achado %d)" % src.count(ANCORA4)
src = src.replace(ANCORA4, NOVO4)

b["jsonata"] = src

marcador = src.split("\n", 1)[0]
corpo = src.split("\n", 1)[1] if marcador.startswith("#python") else src
ast.parse(corpo)
L("TRAVA_OK: sintaxe Python valida")

assert [x.get("name") for x in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
assert fluxo.get("tree") == sig_tree_antes, "tree mudou"
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVA_OK: apenas %s mudou" % BLOCO)

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe="")
fb = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb).decode()))
assert rt == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_bugn_p3v2_8451.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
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
    L("FALHOU apos 25 tentativas.")
    open("_bugn_p3v2_8451.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s tem_chave_rfq_item=%s tem_itens_pacote_txt=%s" % (
    MARK in b2["jsonata"], "chave_rfq_item" in b2["jsonata"], "itens_pacote_txt" in b2["jsonata"]))
open("_bugn_p3v2_8451.txt", "w", encoding="utf-8").write("\n".join(log))
