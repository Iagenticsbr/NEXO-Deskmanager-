import json, urllib.request, ssl, time, sys, io, base64, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post

CTX = ssl.create_default_context()
TOK = login()
d = json.loads(api_post(TOK, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}))
F = json.loads(d["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in F["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
ADM = FRAMES["adm"]; MASTER = MASTERS[0]
d95 = json.loads(api_post(TOK, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}))
import re as _re
html = next(b for b in json.loads(d95["TMaestro"]["Fluxo"])["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
OPS = _re.search(r'OPS="([^"]+)"', html).group(1)


def sign(email, nome="Teste", ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def hj(url, payload, t=170):
    req = urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=t).read().decode("utf-8", "replace"))


def ops(payload, t=170):
    return hj(OPS, payload, t)


def tbl(path, payload, method="POST"):
    Hh = {"Authorization": TOK, "Content-Type": "application/json"}
    req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=Hh, method=method)
    return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")


def lst(tid, q=""):
    return json.loads(tbl("TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"})).get("root") or []


buf = io.StringIO()
def log(*a): buf.write(" ".join(str(x) for x in a) + "\n")

mctx = sign(MASTER, "Ronaldo Bueno")
COMPRADOR = "reg.comp177@teste.local"; APROVADOR = "reg.apr177@teste.local"
cctx = sign(COMPRADOR, "Comprador 177"); actx = sign(APROVADOR, "Aprovador 177")
sfx = hex(int(time.time()))[2:].upper()[:8]
pac = "RFQ-REG177" + sfx
L1 = pac + "-01"; L2 = pac + "-02"
rc_code = "RC-REG177" + sfx + "-01"
created = {"rc": [], "conv": [], "prop": []}
cfg_bak = json.loads(hj(ADM, {"acao": "ListarAlcadaCompra", "ctx": mctx}).get("faixas_json") or "[]")
try:
    # 2 linhas, 3 fornecedores. A ganha L1(parte)+L2, B ganha L1(parte), C perde tudo (convidado nao vencedor)
    created["rc"].append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": rc_code, "Campo27": L1, "Campo28": "[TESTE REG] Notebook", "Campo29": "100", "Campo31": "500000.00", "Campo33": "Aguardando propostas", "Campo34": "Comprador", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
    created["rc"].append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": rc_code, "Campo27": L2, "Campo28": "[TESTE REG] Monitor", "Campo29": "10", "Campo31": "20000.00", "Campo33": "Aguardando propostas", "Campo34": "Comprador", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
    cA1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn A", "Campo32": "forn.a177@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cB1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn B", "Campo32": "forn.b177@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cC1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn C", "Campo32": "forn.c177@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cA2 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo31": "[TESTE REG] Forn A", "Campo32": "forn.a177@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    created["conv"] += [cA1, cB1, cC1, cA2]
    created["prop"].append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cA1, "Campo28": "[TESTE REG] Forn A", "Campo34": "5000.00", "Campo29": "15", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    created["prop"].append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cB1, "Campo28": "[TESTE REG] Forn B", "Campo34": "5200.00", "Campo29": "10", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    created["prop"].append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cC1, "Campo28": "[TESTE REG] Forn C", "Campo34": "5500.00", "Campo29": "20", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    created["prop"].append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo27": cA2, "Campo28": "[TESTE REG] Forn A", "Campo34": "2000.00", "Campo29": "20", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    time.sleep(3)
    # selecao: L1 split A60/B40, L2 A10 => A e B vencem; C perde
    sel = [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 60}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]},
           {"codigo": L2, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 10}]}]
    rc = ops({"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador 177", "concluir": "S"})
    assert rc.get("ok") == "S", "concluir: %s" % rc
    log("Selecao concluida total=%s" % rc.get("total_geral"))

    # 1) NotificarResultado ANTES de aprovar => bloqueado
    n0 = ops({"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
    log("Notificar antes de aprovar =>", json.dumps(n0, ensure_ascii=False))
    assert n0.get("ok") == "N" and n0.get("aprovacao_pendente") == "S", "deveria bloquear antes da aprovacao"
    log("CRITERIO: notificacao so dispara apos aprovacao OK")

    # 2) configurar faixa e aprovar a selecao
    faixas = [{"empresa": "", "min": 0, "max": 100000000, "aprovador": "Aprovador 177", "aprovador_email": APROVADOR, "papel": ""}]
    assert hj(ADM, {"acao": "SalvarAlcadaCompra", "faixas": faixas, "ctx": mctx}).get("ok") == "S"
    assert hj(ADM, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": "Aprovador 177", "aprovador_email": APROVADOR, "ctx": cctx}).get("ok") == "S"
    assert hj(ADM, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": actx}).get("ok") == "S"
    time.sleep(2)

    # 3) notificar (simulacao)
    n1 = ops({"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S", "autor": "Comprador 177"})
    log("Notificar apos aprovar =>", json.dumps(n1, ensure_ascii=False)[:400])
    assert n1.get("ok") == "S", "notificar: %s" % n1.get("erro")
    det = json.loads(n1["detalhe_json"])
    por_forn = {d["fornecedor"]: d for d in det}
    log("detalhe:", json.dumps(det, ensure_ascii=False))
    # 3 fornecedores convidados => 3 e-mails
    assert len(det) == 3, "esperado 3 e-mails, veio %d" % len(det)
    assert n1["enviados"] == 3, "enviados != 3"
    log("CRITERIO: cada fornecedor convidado recebe EXATAMENTE 1 e-mail (3/3) OK")
    # A = vencedor (2 linhas), B = parcial (1 linha), C = nao_selecionado
    assert por_forn["[TESTE REG] Forn A"]["tipo"] == "vencedor", "A deveria ser vencedor"
    assert por_forn["[TESTE REG] Forn B"]["tipo"] == "vencedor_parcial", "B deveria ser parcial"
    assert por_forn["[TESTE REG] Forn C"]["tipo"] == "nao_selecionado", "C deveria ser nao selecionado"
    log("CRITERIO: vencedor / vencedor parcial / nao selecionado OK")
    assert por_forn["[TESTE REG] Forn C"]["status"] != "BLOQUEADO_PRECO", "e-mail de perdedor tinha preco!"
    log("CRITERIO: e-mail de perdedor sem preco OK")

    # 4) idempotencia: reexecutar nao reenvia
    n2 = ops({"acao": "NotificarResultado", "chaveRFQ": L1, "simular": "S"})
    log("Reexecutar =>", json.dumps({"enviados": n2.get("enviados"), "ja": n2.get("ja_notificados")}, ensure_ascii=False))
    assert n2.get("ok") == "S" and n2.get("enviados") == 0 and n2.get("ja_notificados") == 3, "idempotencia falhou: %s" % n2
    log("CRITERIO: idempotente — reexecucao nao reenvia (0 enviados, 3 ja_notificados) OK")

    # registro no historico (Table10)
    reg = [e for e in lst(10, "RESULTADO:" + pac) if str(e.get("Campo26")) == "RESULTADO:" + pac]
    assert reg, "sem registro de resultado na Table10"
    log("CRITERIO: envio registrado no historico (Table10 RESULTADO) OK")

    log("\n==== TODOS OS CRITERIOS IAG-177 OK ====")
finally:
    for p in created["prop"]:
        try: tbl("TablesMaestro7", {"Chave": p}, "DELETE")
        except Exception: pass
    for c in created["conv"]:
        try: tbl("TablesMaestro6", {"Chave": c}, "DELETE")
        except Exception: pass
    for r in created["rc"]:
        try: tbl("TablesMaestro26", {"Chave": r}, "DELETE")
        except Exception: pass
    for q in ("SELECAO:" + pac, "APROVSEL:" + pac):
        for e in lst(21, q):
            if str(e.get("Campo26")) == q:
                try: tbl("TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
                except Exception: pass
    for q in ("RESULTADO:" + pac,):
        for e in lst(10, q):
            if str(e.get("Campo26")) == q:
                try: tbl("TablesMaestro10", {"Chave": str(e.get("Chave"))}, "DELETE")
                except Exception: pass
    for ln in (L1, L2):
        for e in lst(10, ln):
            if str(e.get("Campo26")) == ln:
                try: tbl("TablesMaestro10", {"Chave": str(e.get("Chave"))}, "DELETE")
                except Exception: pass
    try:
        hj(ADM, {"acao": "SalvarAlcadaCompra", "faixas": cfg_bak, "ctx": mctx})
    except Exception:
        pass
    log("cleanup done")
open("b3_iag177_e2e_out.txt", "w", encoding="utf-8").write(buf.getvalue())
print("written; tail:")
print("\n".join(buf.getvalue().splitlines()[-14:]))
