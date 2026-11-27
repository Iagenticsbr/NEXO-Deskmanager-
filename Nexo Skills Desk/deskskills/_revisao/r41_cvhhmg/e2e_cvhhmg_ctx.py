# -*- coding: utf-8 -*-
"""Roda o E2E-01 do Nexo (nexo-regressao/e2e_fluxo.py, sem alterar o original) no cvhhmg.
Traduz Tables (origem iagentics -> cvhhmg) e usa os webhooks dos Maestros migrados.
Dados de teste rotulados [TESTE REG] e removidos no fim pelo proprio E2E; depois varre residuo."""
import sys, os, json, re, time, base64, importlib.util
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("e2e_fluxo", r"C:\Users\Bueno\Documents\deskskills\nexo-regressao\e2e_fluxo.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)

LOG = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))
TMAP = {int(k): int(v) for k, v in LOG["mapa"]["tables"].items()}
MMAP = LOG["mapa"]["maestros"]
C = Amb("cvhhmg"); TOKEN = C.login()

_orig_tbl = E._tbl
def _tbl_map(TOK, path, payload, method="POST", timeout=60):
    m = re.match(r"TablesMaestro(\d+)(.*)", path)
    if m:
        n = int(m.group(1))
        assert n in TMAP, "Table %d sem mapeamento" % n
        path = "TablesMaestro%d%s" % (TMAP[n], m.group(2))
    return _orig_tbl(TOK, path, payload, method, timeout)
E._tbl = _tbl_map

_orig_post = E._post
def _post_cvh(url, payload, timeout=170):
    # no cvhhmg os fornecedores de teste ainda nao existem: fornecedor novo exige descricao (regra do 8451)
    if isinstance(payload, dict) and payload.get("acao") == "Convidar Fornecedor" and not payload.get("descricao"):
        payload = dict(payload); payload["descricao"] = "[TESTE REG] fornecedor de teste de informatica: notebooks e monitores"
    r = _orig_post(url, payload, timeout)
    if os.environ.get("E2E_DBG") and isinstance(payload, dict) and payload.get("acao") in ("EmpacotarOC", "CadeiaAprovacaoRC"):
        print("   DBG", payload.get("acao"), payload.get("rc_pacote") or payload.get("chaveRFQ"), "->", json.dumps(r, ensure_ascii=False)[:900], flush=True)
        if payload.get("acao") == "EmpacotarOC" and r.get("ok") == "S":
            for tid in (11,):
                rows = E._lst(TOKEN, tid, "")
                print("   DBG T%d->%d ultimas:" % (tid, TMAP[tid]), [(x.get("Chave"), x.get("Campo26"), x.get("Campo27"), x.get("Campo28")) for x in rows[-5:]], flush=True)
    return r
E._post = _post_cvh

d, F = C.pull(98272)
CST = {c["key"]: c["value"] for c in F["constants"]}
d95, f95 = C.pull(98270)
html = next(b for b in f95["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
OPS = re.search(r'OPS="([^"]+)"', html).group(1)
assert "cvhhmg.98277." in OPS, "OPS nao aponta p/ o 98277 do cvhhmg"
FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
assert all("cvhhmg." in v for v in FRAMES.values()), "frame apontando fora do cvhhmg"
MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
ctx = {"TOKEN": TOKEN, "F8238": F, "CST": CST, "SECRET": str(CST["CST_NX_SECRET"]), "MASTERS": MASTERS, "MASTER": MASTERS[0],
       "FRAMES": FRAMES, "OPS": OPS, "SESSION_SECRET": str(CST.get("CST_SESSION_SECRET", "")),
       "SESSION_TTL": int(CST.get("CST_SESSION_TTL", "1800") or "1800"), "MAESTRO_URL": CST["CST_MAESTRO_URL"],
       "RFQ8195": MMAP["8195"]["destino"]["token"], "SOURCING8451": MMAP["8451"]["destino"]["token"],
       "PORTAL8474": MMAP["8474"]["destino"]["token"]}
for k in ("MAESTRO_URL", "RFQ8195", "SOURCING8451", "PORTAL8474"):
    assert "cvhhmg." in ctx[k], k

