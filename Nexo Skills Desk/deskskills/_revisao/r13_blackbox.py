# -*- coding: utf-8 -*-
"""R13 caixa-preta SEGURA: chama SOMENTE acoes de leitura SEM identidade e relata o que vazaria (nao imprime valores sensiveis).
Nenhuma acao de escrita e chamada."""
import sys, re, json, base64, time, hmac, hashlib, ssl, urllib.request, urllib.error
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
SECRET = C["CST_NX_SECRET"]
sslc = ssl.create_default_context()
RX_URL = re.compile(r"https://[a-z0-9]+\.lambda-url\.[a-z0-9-]+\.on\.aws/\?token=iagentics\.(\d{4})\.[A-Za-z0-9]+")
URL = {}
for k, u in FR.items():
    m = RX_URL.search(u)
    URL.setdefault(m.group(1), u.replace("&get=true", ""))
for k in ("rfq", "alc"):
    h = urllib.request.urlopen(urllib.request.Request(FR[k] + "&_v=1"), context=sslc, timeout=90).read().decode("utf-8", "replace")
    for m in RX_URL.finditer(h):
        URL.setdefault(m.group(1), m.group(0))
print("Maestros com URL acessivel por perfil comprador/master:", sorted(URL))
SENS = re.compile(r"senha|password|passwd|secret|token|authorization|api_?key|smtp_?pass|erp_auth", re.I)


def call(mid, payload, ctx=None):
    p = dict(payload)
    if ctx is not None:
        p["ctx"] = ctx
    req = urllib.request.Request(URL[mid], data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        raw = urllib.request.urlopen(req, context=sslc, timeout=120).read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return {"_http": e.code}
    try:
        return json.loads(raw)
    except Exception:
        return {"_raw": raw[:80]}


def varre(o, path="", out=None):
    """acha chaves sensiveis com valor nao vazio, sem imprimir valores"""
    out = out if out is not None else []
    if isinstance(o, dict):
        for k, v in o.items():
            if SENS.search(str(k)) and isinstance(v, (str, int)) and str(v).strip() and str(v).strip().lower() not in ("n", "s", "0", "false", "true"):
                out.append("%s%s(len=%d)" % (path, k, len(str(v))))
            varre(v, path + str(k) + ".", out)
    elif isinstance(o, list):
        for i, v in enumerate(o[:50]):
            varre(v, path, out)
    elif isinstance(o, str) and len(o) > 2 and o[0] in "{[":
        try:
            varre(json.loads(o), path, out)
        except Exception:
            pass
    return out


def resumo(r):
    if "_http" in r:
        return "HTTP %s" % r["_http"]
    keys = {k: (len(v) if isinstance(v, (str, list, dict)) else v) for k, v in r.items() if k not in ("ctx",)}
    return str(keys)[:230]


TESTS = [
    ("8704", {"acao": "Resumo"}, "Resumo executivo (rc/rfq/oc) sem ctx"),
    ("8784", {"acao": "ListarOperadoresDisponiveis"}, "lista de operadores sem ctx"),
    ("8784", {"acao": "ListarCompradoresConfig"}, "config de compradores sem ctx"),
    ("8195", {"acao": "Listar"}, "RFQs (todas) sem ctx"),
    ("8162", {"acao": "ListarRegistros"}, "RCs da alcada sem ctx"),
    ("8276", {"acao": "CarregarConfigAlcada"}, "config de alcada/SMTP sem ctx"),
    ("8276", {"acao": "CarregarConfigRFQ"}, "config RFQ/ERP sem ctx"),
    ("8451", {"acao": "Consultar_CNPJ_Cadastro", "cnpj": "00000000000191"}, "consulta de CNPJ cadastrado sem ctx"),
    ("8197", {"acao": "ListarPedidos"}, "spend: pedidos sem ctx"),
    ("8495", {"acao": "HistoricoContrato", "item": "x"}, "historico de contrato sem ctx"),
    ("8474", {"acao": "Carregar", "token": "token-invalido-auditoria"}, "portal fornecedor com token invalido"),
]
for mid, pl, desc in TESTS:
    if mid not in URL:
        print("[%s] %-34s -> URL nao obtida" % (mid, desc)); continue
    r = call(mid, pl)
    sens = varre(r)
    flag = "VAZA?" if (r.get("ok") == "S" or any(isinstance(v, (list, dict)) and v for k, v in r.items() if k.endswith(("_json", "rfqs", "root")))) else "negado/vazio"
    print("[%s] %-34s -> %-12s %s %s" % (mid, desc, flag, resumo(r), ("| SENSIVEL: " + ", ".join(sens[:8])) if sens else ""))
