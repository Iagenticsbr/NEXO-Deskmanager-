"""Correcao de regressao: restaura a acao SalvarConfigRFQ no Maestro 8495.

Achado durante o trabalho na IAG-42/IAG-180: o front do 8195 (modal de
Configuracao, #ov_cfg) chama 'acao: SalvarConfigRFQ' no 8495, mas esse bloco
nao existe mais no fluxo atual (perdido numa reescrita anterior, junto com
outras regressoes ja identificadas nesta sessao - reply-to, marcador de
assunto). Sem isso, salvar a config da RFQ pela tela falha silenciosamente
(cai no ramo padrao 'backend RFQ Operacoes').

Mapeamento de campos da Table 000008 (Config_RFQ), confirmado lendo o
_snap_to_cfg ja presente no proprio fluxo (funcao inversa):
 Campo26=email_envio, Campo1=prazo_resposta, Campo2=min_cotacoes,
 Campo3=peso_preco, Campo4=peso_prazo, Campo5=peso_condicoes,
 Campo6=fup_intervalo, Campo7=fup_max, Campo8=peso_historico,
 Campo9=prazo_max_entrega, Campo10=peso_qualidade, Campo27=erp_endpoint,
 Campo28=erp_auth, Campo29=instrucoes_mapa, Campo30=prazos_pagamento_aceitos,
 Campo31=regras_aceite, Campo37=acompanhar_oc_endpoint, Campo38=erp_resp_map.

Grava sempre na linha existente (Chave=81, unica linha da config global,
confirmado por leitura direta) -- upsert simples.

Uso: python _fix_salvarconfigrfq.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8495"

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
bkdir = os.path.join("backups", "FIX-SALVARCONFIGRFQ-8495-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8495-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

nomes_antes = [b["name"] for b in fluxo["config"]]
if "PARSE_SalvarConfigRFQ" in nomes_antes:
    L("PARSE_SalvarConfigRFQ ja existe -- nada a fazer.")
    open("_fix_salvarconfigrfq.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

NOVO_JSONATA = '''#python,resultado!
def logica(memoria):
 import requests
 H = {"Authorization": memoria.get("PARSE_Authorization", {}).get("Authorization", ""), "Content-Type": "application/json"}
 b = memoria.get("BEGIN_init", {})
 out = {"ok": "N", "erro": ""}
 try:
  r = requests.post("https://api.desk.ms/TablesMaestro8/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
  rows = (r.json() or {}).get("root") or []
  atual = rows[0] if rows else {}
  def pega(campo_out, default_atual):
   v = b.get(campo_out, None)
   return v if v not in (None, "") else default_atual
  novo = {
   "Chave": atual.get("Chave", ""),
   "Campo26": pega("email_envio", atual.get("Campo26", "")),
   "Campo1": pega("prazo_resposta", atual.get("Campo1", "")),
   "Campo2": pega("min_cotacoes", atual.get("Campo2", "")),
   "Campo3": pega("peso_preco", atual.get("Campo3", "")),
   "Campo4": pega("peso_prazo", atual.get("Campo4", "")),
   "Campo5": pega("peso_condicoes", atual.get("Campo5", "")),
   "Campo6": pega("fup_intervalo", atual.get("Campo6", "")),
   "Campo7": pega("fup_max", atual.get("Campo7", "")),
   "Campo8": pega("peso_historico", atual.get("Campo8", "")),
   "Campo9": pega("prazo_max_entrega", atual.get("Campo9", "")),
   "Campo10": pega("peso_qualidade", atual.get("Campo10", "")),
   "Campo27": pega("erp_endpoint", atual.get("Campo27", "")),
   "Campo28": pega("erp_auth", atual.get("Campo28", "")),
   "Campo29": pega("instrucoes_mapa", atual.get("Campo29", "")),
   "Campo30": pega("prazos_pagamento_aceitos", atual.get("Campo30", "")),
   "Campo31": pega("regras_aceite", atual.get("Campo31", "")),
   "Campo37": pega("acompanhar_oc_endpoint", atual.get("Campo37", "")),
   "Campo38": pega("erp_resp_map", atual.get("Campo38", "")),
  }
  rp = requests.put("https://api.desk.ms/TablesMaestro8", headers=H, json={"TTableMaestro": novo}, timeout=30)
  out["ok"] = "S" if rp.status_code == 200 else "N"
  if rp.status_code != 200:
   out["erro"] = "Falha ao gravar config (%d)" % rp.status_code
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
'''

novo_bloco = {"name": "PARSE_SalvarConfigRFQ", "jsonata": NOVO_JSONATA}
fluxo["config"].append(novo_bloco)
L("Bloco 'PARSE_SalvarConfigRFQ' adicionado ao config")

tree_itens = fluxo["tree"].split(";")
caminho_true = next((x for x in tree_itens if x.endswith(".TRUE_Existe_Tipo_de_Acao")), None)
assert caminho_true, "nao encontrei o caminho de TRUE_Existe_Tipo_de_Acao"
caminho_case = caminho_true + ".CASE_SalvarConfigRFQ"
caminho_parse = caminho_case + ".PARSE_SalvarConfigRFQ"

novo_bloco_case = {"name": "CASE_SalvarConfigRFQ", "statement": '{{BEGIN_init.acao}}="SalvarConfigRFQ"'}
fluxo["config"].append(novo_bloco_case)
L("Bloco 'CASE_SalvarConfigRFQ' adicionado ao config (statement confirmado no formato real)")

fluxo["tree"] = fluxo["tree"] + ";" + caminho_case + ";" + caminho_parse
L("Tree atualizada com: %s e %s" % (caminho_case, caminho_parse))

ast.parse(NOVO_JSONATA.split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe do bloco Python valida")

# travas finais: nada existente foi removido/alterado, so adicoes
orig = json.loads(fluxo_str_orig)
nomes_orig = [b["name"] for b in orig["config"]]
nomes_novo = [b["name"] for b in fluxo["config"]]
assert nomes_novo[:len(nomes_orig)] == nomes_orig, "blocos originais foram alterados/reordenados!"
by_name_orig = {b["name"]: b for b in orig["config"]}
for b in fluxo["config"]:
    if b["name"] in by_name_orig:
        assert b == by_name_orig[b["name"]], "bloco existente '%s' foi modificado!" % b["name"]
L("TRAVA_OK: nenhum bloco existente foi alterado, so 2 blocos novos adicionados")
assert fluxo["tree"].startswith(orig["tree"]), "tree original foi alterada, nao so estendida!"
L("TRAVA_OK: tree original preservada, so estendida no final")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_fix_salvarconfigrfq.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_fix_salvarconfigrfq.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
nomes2 = [b["name"] for b in f2["config"]]
ok1 = "PARSE_SalvarConfigRFQ" in nomes2
ok2 = "CASE_SalvarConfigRFQ" in nomes2
ok3 = "CASE_SalvarConfigRFQ.PARSE_SalvarConfigRFQ" in f2["tree"]
L("VERIFICACAO: parse_ok=%s case_ok=%s tree_ok=%s total_blocos=%d" % (ok1, ok2, ok3, len(nomes2)))
open("_fix_salvarconfigrfq.txt", "w", encoding="utf-8").write("\n".join(log))
