"""Executa localmente o bloco MiaComando v2 contra os dados VIVOS (somente leitura: nenhum comando que grava e chamado).
Uso: python r5_test_local.py"""
import sys, json, time, hmac, hashlib, base64, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r5_comandos_backend as r5

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
MASTER_EMAIL = MASTERS.split(",")[0].strip()


def sign(email, nome):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def run(code, comando, email=MASTER_EMAIL, nome="Ronaldo Bueno"):
    mem = {"BEGIN_init": {"comando": comando, "ctx": sign(email, nome), "op": "4"},
           "PARSE_Config28": {"nx_secret": SECRET, "nx_masters": MASTERS},
           "PARSE_Authorization": {"Authorization": tok}}
    g = {"memoria": mem}
    exec(code.split("\n", 1)[1], g)
    return g["resultado"]


def show(tag, r):
    j = json.loads(r.get("cmd_json") or "{}") if r.get("ok") == "S" else {}
    print("--", tag, "| ok=%s erro=%s | tipo=%s" % (r.get("ok"), r.get("erro"), j.get("tipo")))
    return j


CODE = r5.COMANDO2
out = io.open("r5_test_out.txt", "w", encoding="utf-8")
j = show("/ajuda", run(CODE, "/ajuda")); print(j.get("resposta", "")[:200].replace("\n", " | "))
j = show("/rc (lista)", run(CODE, "/rc"))
print("total", j.get("total"), "| itens", len(j.get("itens", [])), "| ex:", [(i["rc"], i["etapa"], i["valor_fmt"]) for i in j.get("itens", [])[:3]])
rc_code = (j.get("itens") or [{}])[0].get("rc")
pac_code = (j.get("itens") or [{}])[0].get("pacote")
j = show("/rc %s" % rc_code, run(CODE, "/rc %s" % rc_code))
print({k: j.get(k) for k in ("resposta", "total_fmt", "aprovador", "necessidade", "urgencia")}, "itens", len(j.get("itens", [])), "rfqs", len(j.get("rfqs", [])), "trilha", len(j.get("trilha", [])))
j = show("/rc filtro 'notebook'", run(CODE, "/rc notebook")); print(j.get("resposta"))
j = show("/rc RC-INEXISTENTE-123", run(CODE, "/rc RC-INEXISTENTE-123")); print(j.get("resposta"))
j = show("/rfq (lista)", run(CODE, "/rfq")); print("itens", len(j.get("itens", [])), j.get("resposta"))
# RC com RFQ: pega a primeira RFQ da lista e a RC dela
rfq0 = (j.get("itens") or [{}])[0]
j = show("/rfq <RC %s>" % rfq0.get("rc"), run(CODE, "/rfq %s" % rfq0.get("rc")))
for it in j.get("itens", []):
    print({k: it.get(k) for k in ("rfq", "item", "situacao", "criada", "dias", "convites", "respondidos", "selecao")}, "props", len(it.get("propostas", [])), "ocs", len(it.get("ocs", [])))
j = show("/rfq <RC sem rfq>", run(CODE, "/rfq %s" % rc_code)); print(j.get("resposta"))
j = show("/mia", run(CODE, "/mia")); print(j.get("resposta", "")[:120].replace("\n", " | "))
j = show("/mia spend", run(CODE, "/mia spend")); print(j.get("resposta")); print("kpis", j.get("kpis")); print("graficos", [(g["id"], g["tipo"], len(g["labels"])) for g in j.get("graficos", [])])
j = show("/spend", run(CODE, "/spend")); 
j = show("/mia quais rcs paradas", run(CODE, "/mia quais rcs paradas")); print(j.get("texto_pergunta"))
j = show("/nova 10 canetas", run(CODE, "/nova 10 canetas")); print(j.get("texto_rc"))
# escopo: solicitante (nao master) so ve as proprias
j = show("/rc como solicitante", run(CODE, "/rc", email="sem.perfil.teste@example.com", nome="Rodrigo Bueno"))
print("solicitante total", j.get("total"), "| solicitantes distintos:", sorted(set(i["solicitante"] for i in j.get("itens", []))))
j = show("/mia spend como solicitante", run(CODE, "/mia spend", email="sem.perfil.teste@example.com", nome="Rodrigo Bueno")); print(j.get("resposta", "")[:200].replace("\n", " | "))
j = show("/rfq como solicitante", run(CODE, "/rfq", email="sem.perfil.teste@example.com", nome="Rodrigo Bueno")); print("itens", len(j.get("itens", [])))
j = show("/foo", run(CODE, "/foo")); print(j.get("resposta"))

