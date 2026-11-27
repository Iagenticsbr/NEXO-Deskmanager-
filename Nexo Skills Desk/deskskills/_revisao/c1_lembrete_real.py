"""Teste real do /lembrete (fornecedor e aprovador) contra RFQ/RC reais do escopo master.
Registra os eventos (FUP:/AvisoLembrete) + trilha, verifica, e LIMPA (Ativo=0) no final."""
import sys, json, base64, hmac, hashlib, time, ssl, urllib.request
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV

CTX = ssl.create_default_context()
tok = login()


def tbl(n, q=""):
    out = api_post(tok, "/TablesMaestro%d/lista" % n, {"Pesquisa": q, "Ativo": "1"}, extra={"Origem": "Construtor", "App": "Ticket"}, host="https://api.desk.ms")
    return json.loads(out).get("root") or []


import requests
AUTH = tok


def inativar(tid, chave):
    try:
        r = requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers={"Authorization": AUTH, "Content-Type": "application/json"}, json={"TTableMaestro": {"Chave": str(chave), "Ativo": "0"}}, timeout=30)
        return r.status_code == 200
    except Exception as e:
        print("  limpeza falhou", tid, chave, str(e)[:80])
        return False


F8238 = json.loads(api_post(tok, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
fluxo = json.loads(F8238["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in fluxo["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
MASTER = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()][0]
FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
URL = FRAMES["mia"]


def sign(email, nome, ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def cmd(texto):
    req = urllib.request.Request(URL.replace("&get=true", ""), data=json.dumps({"acao": "MiaComando", "ctx": sign(MASTER, "Ronaldo Bueno"), "comando": texto, "op": "4"}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    d = json.loads(urllib.request.urlopen(req, context=CTX, timeout=170).read().decode("utf-8", "replace"))
    assert d.get("ok") == "S", d
    return json.loads(d["cmd_json"])


rfqs = tbl(26)
assert rfqs, "sem RFQs"
cod_rfq = str(rfqs[0].get("Campo27"))
cod_rc = str(rfqs[0].get("Campo26"))
print("RFQ real:", cod_rfq, "| RC:", cod_rc)

ev0_keys = set(str(x.get("Chave")) for x in tbl(21))
t10_0 = set(str(x.get("Chave")) for x in tbl(10))

r = cmd("/lembrete fornecedor " + cod_rfq)
print("fornecedor ->", r["tipo"], "|", r["resposta"][:90])
assert r["tipo"] == "lembrete_ok", r
ra = cmd("/lembrete aprovador " + cod_rc)
print("aprovador ->", ra["tipo"], "|", ra["resposta"][:90])
assert ra["tipo"] == "lembrete_ok", ra

ev1 = tbl(21)
novos = [x for x in ev1 if str(x.get("Chave")) not in ev0_keys]
fup = [x for x in novos if str(x.get("Campo26", "")).startswith("FUP:") and str(x.get("Campo27")) == "LembreteFornecedorSolicitado"]
av = [x for x in novos if str(x.get("Campo27")) == "AvisoLembrete"]
print("novos eventos T21:", len(novos), "| FUP:", len(fup), "| AvisoLembrete:", len(av))
assert fup, "FUP nao registrado"
assert av, "AvisoLembrete nao registrado"

limpos = 0
for x in novos:
    if inativar(21, x.get("Chave")):
        limpos += 1
for x in tbl(10):
    if str(x.get("Chave")) not in t10_0 and str(x.get("Campo29")) == "lembrete":
        if inativar(10, x.get("Chave")):
            limpos += 1
print("eventos de teste inativados:", limpos)
# confirma limpeza
rest = [x for x in tbl(21) if str(x.get("Chave")) not in ev0_keys]
print("residuo T21 apos limpeza:", len(rest))
print("LEMBRETE REAL OK")
