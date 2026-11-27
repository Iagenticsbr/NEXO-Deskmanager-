# -*- coding: utf-8 -*-
"""iagenticshmg: cria o operador Vinicius Ferreira (perfil 4 Administrador, igual ao Ronaldo) e o registra no Nexo
como master + comprador + gestor + superaprovador. Nao imprime senha nem segredos."""
import sys, json, time, base64, hmac, hashlib, secrets, string, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb("hmg"); A.login()
H = {"Authorization": A.tok, "Content-Type": "application/json"}
api = lambda p, b, m="POST": requests.request(m, "https://api.desk.ms" + p, headers=H, json=b, timeout=60)
EM = "vinicius.ferreira@iagentics.com.br"

def achar():
    r = api("/Operadores/lista", {"Pesquisa": "", "Ativo": "", "Colunas": {"Chave": "on", "Email": "on"}, "Ordem": []}).json()
    return [o for o in (r.get("root") or []) if str(o.get("Email", "")).strip().lower() == EM]

ex = achar()
if ex:
    chave = str(ex[0]["Chave"]); print("operador ja existia:", chave)
else:
    alf = string.ascii_letters + string.digits
    senha = "".join(secrets.choice(alf) for _ in range(14)) + "#9a"
    op = {"Chave": "", "Nome": "Vinicius", "Sobrenome": "Ferreira", "Email": EM, "Login": "vinicius.ferreira",
          "Senha": senha, "ConfirmaSenha": senha, "MudarSenha": "on", "BoasVindas": "on", "Admin": "on", "Gerente": "off",
          "Acesso": "on", "Microsoft": "off", "Google": "off", "GrupoPrincipal": "000034", "Perfil": "4", "Perfatop": "on", "MarcarTodos": "on"}
    r = api("/Operadores", {"TOperador": op}, "PUT")
    print("PUT operador:", r.status_code, r.text[:200])
    time.sleep(2)
    ex = achar()
    assert ex, "operador nao apareceu"
    chave = str(ex[0]["Chave"])
d = api("/Operadores", {"Chave": chave}).json().get("TOperador") or {}
print("operador:", chave, d.get("Nome"), d.get("Sobrenome"), d.get("Email"), "| login", d.get("Login"), "| perfil", d.get("Perfil"),
      "| grupo", d.get("GrupoPrincipal"), "| admin", d.get("Admin"), "| acesso", d.get("Acesso"))

# Nexo: perfil master com todas as visoes
d33, f33 = A.pull(8533)
CST = {c["key"]: c["value"] for c in f33["constants"]}
FR = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
SEC = str(CST["CST_NX_SECRET"]); MASTER = [x.strip() for x in CST["CST_NX_MASTERS"].split(",") if x.strip()][0]
def sign(email, nome):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SEC.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig
post = lambda b: requests.post(FR["adm"].replace("&get=true", ""), json=b, timeout=170).json()
mctx = sign(MASTER, "Ronaldo Bueno")
r = post({"acao": "SalvarPerfil", "email": EM, "nome": "Vinicius Ferreira", "chave_operador": chave,
          "perfis": ["master", "comprador", "gestor", "superaprovador"], "ctx": mctx})
print("SalvarPerfil:", r)
time.sleep(2)
perfis = json.loads(post({"acao": "ListarPerfis", "ctx": mctx}).get("perfis_json") or "[]")
print("perfis no Nexo:", [(p.get("email"), p.get("perfis"), p.get("ativo")) for p in perfis])
h = post({"acao": "HomePerfil", "ctx": sign(EM, "Vinicius Ferreira")})
hj = json.loads(h.get("home_json") or "{}")
print("Home do Vinicius -> papeis:", [p.get("id") for p in hj.get("papeis", [])], "| perfis:", (hj.get("usuario") or {}).get("perfis"))
