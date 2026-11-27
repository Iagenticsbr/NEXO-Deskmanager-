"""E2E IAG-47: HomePerfil + MiaComando por perfil, via webhook do 8784 (frame 'adm' aponta p/ 8784)."""
import sys, json, base64, hmac, hashlib, time, ssl, urllib.request
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV

CTX = ssl.create_default_context()
tok = login()
F8238 = json.loads(api_post(tok, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
fluxo = json.loads(F8238["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in fluxo["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
URL8784 = FRAMES.get("adm") or FRAMES.get("apr") or FRAMES.get("minhas")
MASTER = MASTERS[0]
print("URL 8784:", URL8784.split("?")[0])
print("MASTER:", MASTER)


def sign(email, nome, ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def call(payload, timeout=170):
    req = urllib.request.Request(URL8784.replace("&get=true", ""), data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=timeout).read().decode("utf-8", "replace"))


def home(email, nome, op=""):
    d = call({"acao": "HomePerfil", "ctx": sign(email, nome), "op": op})
    assert d.get("ok") == "S", "HomePerfil ok!=S: %s" % d.get("erro")
    return json.loads(d["home_json"])


def cmd(email, nome, texto, op=""):
    d = call({"acao": "MiaComando", "ctx": sign(email, nome), "comando": texto, "op": op})
    assert d.get("ok") == "S", "MiaComando ok!=S: %s" % d.get("erro")
    return json.loads(d["cmd_json"])


print("\n== HomePerfil ==")
hm = home(MASTER, "Ronaldo Bueno")
papeis_m = [p["id"] for p in hm["papeis"]]
print("master papeis:", papeis_m, "| padrao:", hm["papel_padrao"])
assert set(papeis_m) == {"solicitante", "aprovador", "comprador", "gestor"}, papeis_m
for k in ("solicitante", "aprovador", "comprador", "gestor"):
    assert k in hm["home"], k
assert "fila_categoria" in hm["home"]["comprador"]
assert "sem_comprador" in hm["home"]["gestor"]
assert "pendencias" in hm["home"]["aprovador"]
assert "minhas" in hm["home"]["solicitante"] and "rascunhos" in hm["home"]["solicitante"]

hs = home("ninguem.teste.iag47@example.com", "Fulano Teste")
papeis_s = [p["id"] for p in hs["papeis"]]
print("solicitante-only papeis:", papeis_s, "| padrao:", hs["papel_padrao"])
assert papeis_s == ["solicitante"], papeis_s
assert hs["papel_padrao"] == "solicitante"
assert set(hs["home"].keys()) == {"solicitante"}, list(hs["home"].keys())

chaves = {k: set(hm["home"][k].keys()) for k in hm["home"]}
assert chaves["comprador"] != chaves["gestor"]
assert chaves["aprovador"] != chaves["solicitante"]
assert chaves["comprador"] != chaves["aprovador"]
print("OK: cada papel tem blocos distintos")

print("\n== MiaComando ==")
a = cmd(MASTER, "Ronaldo Bueno", "/ajuda")
assert a["tipo"] == "ajuda" and "/rc" in a["resposta"] and "/rfq" in a["resposta"]
print("/ajuda OK")
c = cmd(MASTER, "Ronaldo Bueno", "/rc 10 notebooks dell")
assert c["tipo"] == "abrir_rc" and "notebooks" in c["texto_rc"]
print("/rc OK ->", c["texto_rc"])
x = cmd(MASTER, "Ronaldo Bueno", "/foobar")
assert x["tipo"] == "erro" and "nao existe" in x["resposta"].lower()
print("/foobar OK (erro claro)")
r = cmd(MASTER, "Ronaldo Bueno", "/rfq")
print("/rfq master tipo:", r["tipo"])
assert r["tipo"] in ("info", "abrir_rfq", "lista_rfq")
if r["tipo"] == "abrir_rfq":
    assert r.get("navegar", {}).get("frame") == "rfq" and r["navegar"]["view"].startswith("rfq:")
    print("  -> abre RFQ", r["rfq"], "navegar:", r["navegar"])
elif r["tipo"] == "lista_rfq":
    print("  -> %d cards" % len(r["itens"]))
na = cmd("ninguem.teste.iag47@example.com", "Fulano Teste", "/aprovar PAC-xyz")
assert na["tipo"] == "erro" and "aprovador" in na["resposta"].lower()
print("/aprovar negado p/ solicitante OK")
ar = cmd(MASTER, "Ronaldo Bueno", "/aprovar PAC-inexistente-xyz")
assert ar["tipo"] == "info" and "nao encontrei" in ar["resposta"].lower()
print("/aprovar RC inexistente OK (info)")
lb = cmd(MASTER, "Ronaldo Bueno", "/lembrete")
assert lb["tipo"] == "erro"
print("/lembrete sem args OK (erro)")
lf = cmd(MASTER, "Ronaldo Bueno", "/lembrete fornecedor RFQ-inexistente-01")
print("/lembrete fornecedor inexistente tipo:", lf["tipo"])
assert lf["tipo"] == "info"
la = cmd(MASTER, "Ronaldo Bueno", "/lembrete aprovador PAC-inexistente")
assert la["tipo"] == "info"
print("/lembrete aprovador inexistente OK (info)")
d = call({"acao": "HomePerfil", "ctx": "lixo.invalido", "op": ""})
assert d.get("ok") == "N", "ctx invalido deveria falhar"
print("ctx invalido -> ok=N OK")
print("\nTODOS OS CRITERIOS E2E OK")
