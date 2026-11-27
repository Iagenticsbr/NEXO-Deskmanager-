# -*- coding: utf-8 -*-
"""R13 - testes NEGATIVOS sistematicos no 8784 (guard HMAC por nivel). Payload vazio: nenhum dado e criado/alterado.
Antes: confere (estatico) que o guard e a PRIMEIRA operacao de cada acao protegida."""
import sys, re, json, base64, time, hmac, hashlib, ssl, urllib.request, urllib.error
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
URL = FR["adm"].replace("&get=true", "")
d8, f8, _ = dd.pull("8784")
by = {b["name"]: b for b in f8["config"]}
RXN = re.compile(r"_nx_guard\(memoria,\s*['\"](\w+)['\"]\)")
guarded = {}
print("== posicao do guard (deve vir antes de qualquer requests/put) ==")
mal = []
for b in f8["config"]:
    if not b["name"].startswith("PARSE_"):
        continue
    code = b["jsonata"]
    m = RXN.search(code)
    if not m:
        continue
    guarded[b["name"][6:]] = m.group(1)
    corpo_pos = m.start()
    # primeira chamada de rede FORA da definicao do guard (que tambem usa requests): procura apos a chamada
    resto = code[m.end():]
    antes_do_guard_fora_da_def = code[:m.start()]
    # a definicao do guard contem 'requests.post' (leitura de perfil). Qualquer put/delete antes da chamada seria problema:
    if re.search(r"requests\.(put|delete)\(", antes_do_guard_fora_da_def.split("def _nx_guard")[0]):
        mal.append(b["name"])
print("   acoes protegidas:", len(guarded), "| com escrita ANTES do guard:", mal or "nenhuma")


def sign(email, nome="Auditoria", ttl=600, secret=None):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new((secret or SECRET).encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


MASTER = MASTERS.split(",")[0].strip()
KINDS = [("sem ctx", ""), ("assinatura forjada", sign(MASTER) + "x"), ("expirado", sign(MASTER, ttl=-30)), ("secret errado", sign(MASTER, secret="nxk_errado_auditoria")),
         ("usuario sem perfil", sign("sem.perfil.auditoria@example.com")), ("comprador", sign("marcos.farinha@iagenticsbr.com", "Marcos Farinha"))]
sslc = ssl.create_default_context()


def call(acao, ctx):
    p = {"acao": acao}
    if ctx:
        p["ctx"] = ctx
    req = urllib.request.Request(URL, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = json.loads(urllib.request.urlopen(req, context=sslc, timeout=120).read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return None, "HTTP %s" % e.code
    return r.get("ok"), str(r.get("erro", ""))


def negado(ok, erro):
    return ok == "N" and re.search(r"permiss|sess|Sessao|invalida|expirada", erro, re.I) is not None


falhas = []
ordem = {"master": 0, "superaprovador": 1, "gestor": 2, "qualquer": 3}
for acao, nivel in sorted(guarded.items(), key=lambda z: (ordem.get(z[1], 9), z[0])):
    linha = []
    for nome, ctx in KINDS:
        ok, erro = call(acao, ctx)
        den = negado(ok, erro)
        esperado_negado = True if nome in ("sem ctx", "assinatura forjada", "expirado", "secret errado") else (nivel != "qualquer")
        marca = "ok" if den == esperado_negado else "XX"
        if marca == "XX":
            falhas.append((acao, nivel, nome, ok, erro[:60]))
        linha.append("%s:%s" % (nome.split()[0][:6], "neg" if den else "PASSA"))
    print("%-15s %-34s %s" % (nivel, acao, " ".join(linha)))
print("\nDIVERGENCIAS (guard nao se comportou como o nivel exige):", len(falhas))
for x in falhas:
    print("  ", x)
