# -*- coding: utf-8 -*-
"""IAG-313: roda o E2E-01 do Nexo (nexo-regressao/e2e_fluxo.py, SEM alterar o original) no hmg (iagenticshmg).

- Mapa de Maestros prod -> hmg: 8238->8533, 8195->8531, 8495->8538, 8451->8536, 8474->8537, 8784->8545.
  As Tables tem os mesmos numeros no hmg (backup iagenticshmg-20261130).
- E-mails: todo endereco "<x>@teste.local" vira o modelo --email (ex.: marcos.farinha+{x}@iagenticsbr.com)
  nas chamadas (Maestros, Tables e assinatura do ctx) e volta ao original nas respostas, para o E2E seguir comparando.
  Sem --email, os enderecos ficam @teste.local.
- Antes de qualquer gravacao confere que todos os webhooks/frames/OPS apontam para o hmg.
- O proprio E2E restaura a flag aprovacao_gestor e as faixas de alcada no finally e limpa os dados [TESTE REG];
  este script tambem grava os valores originais em _estado_antes.json (para voltar na mao se cair no meio).

uso:  python e2e_hmg.py --sonda                      (so leitura: monta o contexto e mostra os destinos)
      python e2e_hmg.py --rodar [--email "marcos.farinha+{x}@iagenticsbr.com"]
Nunca imprime segredos (chaves, tokens, CST_NX_SECRET)."""
import os, sys, json, re, time, base64, urllib.parse, importlib.util
import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
DESK = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills"
_ARGV = sys.argv[1:]
ENV = os.path.join(DESK, "maestro-desk-manager", _ARGV[_ARGV.index("--env") + 1] if "--env" in _ARGV else ".env.hmg")
env = dict(l.strip().split("=", 1) for l in open(ENV, encoding="utf-8") if "=" in l and not l.startswith("#"))
print("credencial:", os.path.basename(ENV))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg", "este script so roda no hmg"
HOST = "https://iagenticshmg.desk.ms"
MAPA = {"8238": "8533", "8195": "8531", "8495": "8538", "8451": "8536", "8474": "8537", "8784": "8545"}
ARGS = sys.argv[1:]
MODELO = ""
if "--email" in ARGS:
    MODELO = ARGS[ARGS.index("--email") + 1]
    assert "{x}" in MODELO and "@" in MODELO

spec = importlib.util.spec_from_file_location("e2e_fluxo", os.path.join(DESK, "nexo-regressao", "e2e_fluxo.py"))
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)

TOKEN = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]},
                      json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
assert isinstance(TOKEN, str) and len(TOKEN) > 20, "login falhou"


def pull(ch):
    corpo = urllib.parse.urlencode({"Dados": json.dumps({"Chave": ch}), "Origem": "Construtor", "App": "Ticket"})
    d = requests.post(HOST + "/Maestro", data=corpo, headers={"Authorization": TOKEN, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, timeout=120).json()
    return d["TMaestro"], json.loads(d["TMaestro"]["Fluxo"])


# ---------------- e-mails de teste -> caixa real (ida) e de volta (respostas)
IDA, VOLTA = {}, {}
RX_TL = re.compile(r"([A-Za-z0-9._%+\-]+)@teste\.local")


def _novo(local):
    if local not in IDA:
        n = MODELO.replace("{x}", local.replace("+", "."))
        IDA[local] = n
        VOLTA[n] = local + "@teste.local"
    return IDA[local]


def ida(s):
    return RX_TL.sub(lambda m: _novo(m.group(1)), s) if MODELO else s


def volta(s):
    if not MODELO:
        return s
    for n, o in VOLTA.items():
        s = s.replace(n, o)
    return s


_o_post, _o_tbl, _o_sign = E._post, E._tbl, E._sign


def _post(url, payload, timeout=170):
    payload = json.loads(ida(json.dumps(payload, ensure_ascii=False)))
    r = _o_post(url, payload, timeout)
    return json.loads(volta(json.dumps(r, ensure_ascii=False)))


def _tbl(TOK, path, payload, method="POST", timeout=60):
    payload = json.loads(ida(json.dumps(payload, ensure_ascii=False)))
    return volta(_o_tbl(TOK, path, payload, method, timeout))


def _sign(secret, email, nome="Teste Regressao", ttl=3600):
    return _o_sign(secret, ida(email), nome, ttl)


E._post, E._tbl, E._sign = _post, _tbl, _sign


# ---------------- contexto do hmg (equivalente ao build_ctx, com as chaves do hmg)
def destino(u):
    p = urllib.parse.urlparse(u)
    tem = "iagenticshmg" in u
    return "%s%s | hmg=%s" % (p.netloc, "/..." if p.path else "", tem)


def montar():
    tm, F = pull(MAPA["8238"])
    assert tm["Nome"] == "NEXO"
    CST = {c["key"]: c["value"] for c in F["constants"]}
    tm95, f95 = pull(MAPA["8195"])
    assert tm95["Nome"] == "RFQ Agent"
    html = next(b for b in f95["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
    OPS = re.search(r'OPS="([^"]+)"', html).group(1)
    FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
    MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
    tm51, _ = pull(MAPA["8451"])
    tm74, _ = pull(MAPA["8474"])
    ctx = {"TOKEN": TOKEN, "F8238": F, "CST": CST, "SECRET": str(CST["CST_NX_SECRET"]), "MASTERS": MASTERS, "MASTER": MASTERS[0],
           "FRAMES": FRAMES, "OPS": OPS, "SESSION_SECRET": str(CST.get("CST_SESSION_SECRET", "")),
           "SESSION_TTL": int(CST.get("CST_SESSION_TTL", "1800") or "1800"), "MAESTRO_URL": CST["CST_MAESTRO_URL"],
           "RFQ8195": tm95["Token"], "SOURCING8451": tm51["Token"], "PORTAL8474": tm74["Token"]}
    nomes = {"8451": tm51["Nome"], "8474": tm74["Nome"]}
    return ctx, nomes


ctx, nomes = montar()
alvos = {"OPS (8538)": ctx["OPS"], "MAESTRO_URL": ctx["MAESTRO_URL"], "RFQ (8531)": ctx["RFQ8195"],
         "Sourcing (8536)": ctx["SOURCING8451"], "Portal (8537)": ctx["PORTAL8474"]}
alvos.update({"frame " + k: v for k, v in ctx["FRAMES"].items()})
print("Maestros hmg:", nomes)
print("master (assina o ctx):", ctx["MASTER"].split("@")[0][:3] + "...@" + ctx["MASTER"].split("@")[-1])
for k, v in alvos.items():
    print("  %-22s %s" % (k, destino(v)))
fora = [k for k, v in alvos.items() if "iagenticshmg" not in v]
if fora:
    print("ATENCAO: destinos sem 'iagenticshmg' no endereco:", fora)

if "--sonda" in ARGS or "--rodar" not in ARGS:
    sys.exit(0)
assert not fora, "algum destino nao aponta para o hmg; nada foi gravado"

# ---------------- estado global antes (para voltar na mao se o processo cair)
mctx = E._sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")
lc = _o_post(ctx["FRAMES"]["adm"], {"acao": "LerConfigNexo", "ctx": mctx})
la = _o_post(ctx["FRAMES"]["adm"], {"acao": "ListarAlcadaCompra", "ctx": mctx})
estado = {"quando": time.strftime("%Y-%m-%d %H:%M:%S"),
          "aprovacao_gestor": (json.loads(lc.get("config_json") or "{}").get("aprovacao_gestor") or {}).get("ativo", "N"),
          "faixas_alcada": json.loads(la.get("faixas_json") or "[]")}
json.dump(estado, open(os.path.join(AQUI, "_estado_antes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("estado antes: aprovacao_gestor=%s | faixas=%d (salvo em _estado_antes.json)" % (estado["aprovacao_gestor"], len(estado["faixas_alcada"])))

linhas = []
def emit(t):
    linhas.append(t)
    print(t, flush=True)

emit("== E2E-01 hmg inicio %s | e-mails: %s ==" % (time.strftime("%Y-%m-%d %H:%M:%S"), MODELO or "@teste.local"))
ok, etapas = E.run(ctx, emit)
time.sleep(2)
res, det = E.scan_residuo(TOKEN)
emit("\n== residuo [TESTE REG] (Tables 1/26/6/7/10/11/21/25/9): %d %s ==" % (res, det or ""))
lc2 = _o_post(ctx["FRAMES"]["adm"], {"acao": "LerConfigNexo", "ctx": mctx})
la2 = _o_post(ctx["FRAMES"]["adm"], {"acao": "ListarAlcadaCompra", "ctx": mctx})
f2 = (json.loads(lc2.get("config_json") or "{}").get("aprovacao_gestor") or {}).get("ativo", "N")
a2 = json.loads(la2.get("faixas_json") or "[]")
emit("== estado depois: aprovacao_gestor=%s (antes %s) | faixas=%d (antes %d) | restaurado=%s ==" % (
    f2, estado["aprovacao_gestor"], len(a2), len(estado["faixas_alcada"]), f2 == estado["aprovacao_gestor"] and a2 == estado["faixas_alcada"]))
falhas = [n for n, o, _ in etapas if not o]
emit("== E2E-01 hmg fim: %d/%d etapas OK | residuo=%d ==" % (len(etapas) - len(falhas), len(etapas), res))
if MODELO:
    emit("enderecos usados: " + ", ".join(sorted(IDA.values())))
n = len([f for f in os.listdir(AQUI) if f.startswith("rodada_")]) + 1
open(os.path.join(AQUI, "rodada_%d.txt" % n), "w", encoding="utf-8").write("\n".join(linhas))
print("relatorio: rodada_%d.txt" % n)
