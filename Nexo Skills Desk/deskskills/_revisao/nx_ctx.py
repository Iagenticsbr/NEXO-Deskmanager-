import json, base64, hmac, hashlib, time, urllib.request, ssl
SECRET = open("nx_secret.txt").read().strip()
def sign(email, nome="Teste", ttl=3600, secret=SECRET):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(secret.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig
URL = json.load(open("tok8784.json"))["url8784"]
_ctx = ssl.create_default_context()
def call(p):
    r = urllib.request.Request(URL, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(r, context=_ctx, timeout=90).read().decode("utf-8", "replace"))
if __name__ == "__main__":
    M = "ronaldo.bueno@iagentics.com.br"
    print("1 sem ctx      :", call({"acao": "ListarPerfis"}))
    print("2 master       :", str(call({"acao": "ListarPerfis", "ctx": sign(M)}))[:140])
    print("3 sem perfil   :", call({"acao": "ListarPerfis", "ctx": sign("outro@x.com")}))
    print("4 adulterado   :", call({"acao": "ListarPerfis", "ctx": sign(M) + "x"}))
    print("5 expirado     :", call({"acao": "ListarPerfis", "ctx": sign(M, ttl=-10)}))
    print("6 secret errado:", call({"acao": "ListarPerfis", "ctx": sign(M, secret="nxk_errado")}))
    print("7 gestor-acao sem perfil gestor:", call({"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": "x", "ctx": sign("outro@x.com")}))
    print("8 SalvarPerfil self-grant       :", call({"acao": "SalvarPerfil", "email": "outro@x.com", "perfis": ["master"], "ctx": sign("outro@x.com")}))
