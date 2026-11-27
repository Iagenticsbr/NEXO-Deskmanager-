"""BUG CRITICO N-itens - Correcao do PARSE_Aprovar_RC (8162).

Objetivo: ao aprovar UMA linha de RC que pertence a um pacote (Campo52
preenchido com mais de 1 item), aprovar TODAS as linhas do mesmo pacote de
uma vez, gerar 1 RFQ por item aprovado (mesmo padrao RFQ-{bc}-01/02/03), e
corrigir a referencia a TablesMaestro3 (bloqueada, INCIDENTE-000003) para
TablesMaestro26.

Retrocompatibilidade: RC sem Campo52 preenchido é tratada como "pacote de
1 item" (o proprio Chaverc) -- comportamento IDENTICO ao atual pra qualquer
RC que ja existia antes desta correcao.

Efeito colateral SEGURO desta correcao: ao reaprovar o pacote real
PAC-4B92BC3119774040 (chamando Aprovar com QUALQUER uma das 3 chaves do
pacote), os itens -02 e -03 (hoje travados em "Aberto") tambem serao
aprovados e ganharao RFQ -- e a correcao concreta do dano ja existente.

Uso: python _bugn_p1_8162_aprovarrc.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8162"
BLOCO = "PARSE_Aprovar_RC"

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
bkdir = os.path.join("backups", "BUGN-P1-8162-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8162-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)

blocos = {b["name"]: b for b in fluxo["config"]}

NOVO_JSONATA = '''#python,resultado!
def logica(memoria):
 import requests, json, datetime, re
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "rc_code": "", "rfq_code": "", "rfq_criada": "N", "smtpServer": "", "smtpPorta": "", "smtpUser": "", "smtpSenha": "", "smtpFrom": "", "solEmail": "", "solNome": "", "item": "", "qtd": "", "valor": "", "cc": "", "urg": "", "aprovador": "", "motivo": "", "itens_aprovados": "1", "pacote": ""}
 try:
  chave = str(b.get("chave", "")).strip()
  aprovador = str(b.get("aprovador", "")).strip()
  motivo = str(b.get("motivo", "")).strip()
  out["aprovador"] = aprovador
  out["motivo"] = motivo or "Nao informado"
  r = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": chave, "Ativo": "1"}, timeout=30)
  rows_all = (r.json() or {}).get("root") or []
  row = None
  for x in rows_all:
   if str(x.get("Campo26")) == chave or str(x.get("Chave")) == chave:
    row = x; break
  if row is None:
   out["erro"] = "RC nao encontrada: " + chave
   return out

  # BUGN: agrupar por pacote (Campo52). RC sem pacote = pacote de 1 item (ela mesma).
  pacote = str(row.get("Campo52") or "").strip() or str(row.get("Campo26") or "").strip()
  out["pacote"] = pacote
  if str(row.get("Campo52") or "").strip():
   r0 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": pacote, "Ativo": "1"}, timeout=30)
   rows_pac = [x for x in ((r0.json() or {}).get("root") or []) if str(x.get("Campo52") or "").strip() == pacote]
  else:
   rows_pac = [row]
  if not rows_pac:
   rows_pac = [row]

  rc_code = str(row.get("Campo26") or "")
  out["rc_code"] = rc_code
  out["item"] = row.get("Campo27", ""); out["qtd"] = row.get("Campo28", ""); out["valor"] = row.get("Campo30", "")
  out["cc"] = row.get("Campo31", ""); out["urg"] = row.get("Campo29", "")
  out["solEmail"] = row.get("Campo51", ""); out["solNome"] = row.get("Campo32", "")

  rfqs_geradas = []
  itens_ok = 0
  for item_row in rows_pac:
   rc_i = {("Campo%d" % i): (item_row.get("Campo%d" % i) if item_row.get("Campo%d" % i) is not None else "") for i in range(26, 52)}
   upd = dict(rc_i)
   upd["Chave"] = item_row.get("Chave", "")
   upd["Campo33"] = "Aprovado"
   upd["Campo42"] = aprovador
   upd["Campo50"] = aprovador
   r2 = requests.put("https://api.desk.ms/TablesMaestro1", headers=H, json={"TTableMaestro": upd}, timeout=30)
   if r2.status_code != 200:
    continue
   itens_ok += 1
   rc_code_i = rc_i["Campo26"]
   rfq_code_i = rc_code_i.replace("RC-", "RFQ-", 1) if rc_code_i.startswith("RC-") else "RFQ-" + rc_code_i
   r3 = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=H, json={"Pesquisa": rc_code_i, "Ativo": "1"}, timeout=30)
   ja = [x for x in ((r3.json() or {}).get("root") or []) if str(x.get("Campo26")) == rc_code_i]
   if not ja:
    rfq = {"Chave": "", "Campo26": rc_code_i, "Campo27": rfq_code_i, "Campo33": "Aprovado", "Campo34": rc_i["Campo32"], "Campo51": aprovador, "Campo52": rc_i["Campo51"]}
    for n in range(28, 33):
     rfq["Campo%d" % n] = rc_i["Campo%d" % (n - 1)]
    for n in range(35, 51):
     rfq["Campo%d" % n] = rc_i["Campo%d" % (n - 1)]
    r4 = requests.put("https://api.desk.ms/TablesMaestro26", headers=H, json={"TTableMaestro": rfq}, timeout=30)
    if r4.status_code == 200:
     rfqs_geradas.append(rfq_code_i)
   else:
    rfqs_geradas.append(rfq_code_i)

  out["itens_aprovados"] = str(itens_ok)
  rfq_code = rc_code.replace("RC-", "RFQ-", 1) if rc_code.startswith("RC-") else "RFQ-" + rc_code
  out["rfq_code"] = rfq_code
  out["rfq_criada"] = "S" if rfq_code in rfqs_geradas else ("J" if rfqs_geradas else "N")
  if itens_ok == 0:
   out["erro"] = "Falha ao atualizar RC"
   return out
  if len(rows_pac) > 1:
   out["rfqs_pacote"] = ",".join(rfqs_geradas)

  r5 = requests.post("https://api.desk.ms/TablesMaestro4/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  rows4 = (r5.json() or {}).get("root") or []
  em = None
  for x in rows4:
   if str(x.get("Campo26") or "").strip() == "RC_SMTP":
    em = x; break
  if em is None and rows4:
   em = rows4[0]
  em = em or {}
  out["smtpServer"] = em.get("Campo27", "")
  out["smtpSenha"] = em.get("Campo28", "")
  out["smtpUser"] = em.get("Campo29", "")
  out["smtpFrom"] = em.get("Campo30", "")
  out["smtpPorta"] = str(em.get("Campo1", "") or "587")
  out["usarNotificacaoInterna"] = "N" if (out["smtpServer"] and out["smtpUser"] and out["smtpSenha"] and out["smtpFrom"]) else "S"
  out["ok"] = "S"
  try:
   aud = {"Chave": "", "Campo26": pacote, "Campo27": "Aprovacao", "Campo28": aprovador or "sistema",
          "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Campo30": motivo,
          "Campo31": json.dumps({"valor": row.get("Campo30", ""), "rfq_code": out["rfq_code"], "rfq_criada": out["rfq_criada"], "itens_aprovados": out["itens_aprovados"]}, ensure_ascii=False)}
   requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": aud}, timeout=15)
  except Exception:
   pass
  try:
   r5n = requests.post("https://api.desk.ms/TablesMaestro5/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
   cfg5 = ((r5n.json() or {}).get("root") or [{}])[0]
   evento = "aprovacao"
   sufixo_itens = (" (" + out["itens_aprovados"] + " itens do pacote)") if len(rows_pac) > 1 else ""
   titulo = "RC " + rc_code + " aprovada" + sufixo_itens
   msg = "RC *" + rc_code + "* aprovada por *" + (aprovador or "sistema") + "*" + sufixo_itens + ".\\nItem: " + str(row.get("Campo27", "")) + "\\nValor: R$ " + str(row.get("Campo30", ""))
   slack_url = str(cfg5.get("Campo52", "") or "").strip()
   try: slack_eventos = json.loads(cfg5.get("Campo53") or "[]")
   except Exception: slack_eventos = []
   if slack_url and evento in slack_eventos:
    requests.post(slack_url, json={"text": msg}, timeout=10)
   teams_url = str(cfg5.get("Campo54", "") or "").strip()
   try: teams_eventos = json.loads(cfg5.get("Campo55") or "[]")
   except Exception: teams_eventos = []
   if teams_url and evento in teams_eventos:
    requests.post(teams_url, json={"@type": "MessageCard", "@context": "http://schema.org/extensions", "summary": titulo, "themeColor": "0A7A2F", "title": titulo, "text": msg}, timeout=10)
  except Exception:
   pass
 except Exception as e:
  out["erro"] = str(e)[:300]
 return out
resultado = logica(memoria)
'''

b = blocos[BLOCO]
b["jsonata"] = NOVO_JSONATA
ast.parse(NOVO_JSONATA.split("#python,resultado!\n", 1)[1])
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
    open("_bugn_p1_8162.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_bugn_p1_8162.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
sem_table3 = "TablesMaestro3/" not in b2["jsonata"] and 'TablesMaestro3"' not in b2["jsonata"]
com_pacote = "Campo52" in b2["jsonata"] and "rows_pac" in b2["jsonata"]
L("VERIFICACAO: sem_table3=%s com_logica_pacote=%s" % (sem_table3, com_pacote))
open("_bugn_p1_8162.txt", "w", encoding="utf-8").write("\n".join(log))
