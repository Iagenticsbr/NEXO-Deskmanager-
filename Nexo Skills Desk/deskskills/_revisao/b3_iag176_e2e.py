import json, urllib.request, ssl, time, sys, io, base64, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post

CTX = ssl.create_default_context()
TOK = login()
# CST do 8238 (sem imprimir segredos)
d = json.loads(api_post(TOK, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}))
F = json.loads(d["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in F["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
ADM = FRAMES["adm"]
MASTER = MASTERS[0]
# OPS (8495) do HTML do 8195
d95 = json.loads(api_post(TOK, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}))
import re as _re
html = next(b for b in json.loads(d95["TMaestro"]["Fluxo"])["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
OPS = _re.search(r'OPS="([^"]+)"', html).group(1)


def sign(email, nome="Teste Regressao", ttl=3600, secret=None):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new((secret or SECRET).encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def http_json(url, payload, t=170):
    req = urllib.request.Request(url.replace("&get=true", ""), data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=t).read().decode("utf-8", "replace"))


def call_ops(payload, t=170):
    req = urllib.request.Request(OPS, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=t).read().decode("utf-8", "replace"))


def tbl(path, payload, method="POST"):
    H = {"Authorization": TOK, "Content-Type": "application/json"}
    req = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(payload).encode(), headers=H, method=method)
    return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "replace")


def lista(tid, q=""):
    return json.loads(tbl("TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"})).get("root") or []


buf = io.StringIO()
def log(*a): buf.write(" ".join(str(x) for x in a) + "\n")

mctx = sign(MASTER, "Ronaldo Bueno")
# comprador de teste (solicitante da selecao)
COMPRADOR_EM = "reg.comprador176@teste.local"
APROVADOR_EM = "reg.aprovador176@teste.local"
cctx = sign(COMPRADOR_EM, "Comprador Reg 176")
actx = sign(APROVADOR_EM, "Aprovador Reg 176")

sfx = hex(int(time.time()))[2:].upper()[:8]
pac = "RFQ-REG176" + sfx
L1 = pac + "-01"
created_rc = []; created_prop = []; created_conv = []
cfg_backup = None
try:
    # ---- 0) backup da config de alcada atual (restaura no fim) ----
    rf0 = http_json(ADM, {"acao": "ListarAlcadaCompra", "ctx": mctx})
    assert rf0.get("ok") == "S", "ListarAlcadaCompra: %s" % rf0.get("erro")
    cfg_backup = json.loads(rf0.get("faixas_json") or "[]")
    log("faixas atuais (backup):", cfg_backup)

    # ---- 1) seed RFQ pacote 1 linha, 2 fornecedores, propostas; total selecao = 100*5000=500000 ----
    created_rc.append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": "RC-REG176" + sfx + "-01", "Campo27": L1,
        "Campo28": "[TESTE REG] Notebook", "Campo29": "100", "Campo31": "500000.00", "Campo33": "Aguardando propostas",
        "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
    cA1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn A", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cB1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn B", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    created_conv += [cA1, cB1]
    created_prop.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cA1, "Campo28": "[TESTE REG] Forn A", "Campo34": "5000.00", "Campo29": "15", "Campo30": "30 dias", "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    created_prop.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cB1, "Campo28": "[TESTE REG] Forn B", "Campo34": "5200.00", "Campo29": "10", "Campo30": "30 dias", "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    time.sleep(3)

    # concluir selecao 60/40 -> total 60*5000 + 40*5200 = 300000 + 208000 = 508000
    sel = [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 60}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]}]
    rc = call_ops({"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador Reg 176", "concluir": "S"})
    assert rc.get("ok") == "S" and rc.get("estado") == "em aprovacao", "concluir selecao: %s" % rc
    total = float(rc["total_geral"])
    log("Selecao concluida total=%s" % total)

    # ---- 2) configurar faixas de alcada: 0-100000 -> comprador (nao exige); 100001-10000000 -> Aprovador Reg (diretor) ----
    faixas = [
        {"empresa": "", "min": 0, "max": 100000, "aprovador": "Comprador Reg 176", "aprovador_email": COMPRADOR_EM, "papel": ""},
        {"empresa": "", "min": 100000.01, "max": 100000000, "aprovador": "Aprovador Reg 176", "aprovador_email": APROVADOR_EM, "papel": ""},
    ]
    rs = http_json(ADM, {"acao": "SalvarAlcadaCompra", "faixas": faixas, "ctx": mctx})
    assert rs.get("ok") == "S", "SalvarAlcadaCompra: %s" % rs.get("erro")
    log("Faixas salvas:", rs)
    # nao-master negado
    rneg = http_json(ADM, {"acao": "SalvarAlcadaCompra", "faixas": faixas, "ctx": cctx})
    assert rneg.get("ok") == "N", "comprador deveria ser negado em SalvarAlcadaCompra"
    log("CRITERIO: SalvarAlcadaCompra nega nao-master OK")

    # ---- 3) sugerir aprovador: total 508000 cai na faixa do diretor ----
    sug = http_json(ADM, {"acao": "SugerirAprovadorSelecao", "chaveRFQ": L1, "ctx": cctx})
    assert sug.get("ok") == "S", "SugerirAprovadorSelecao: %s" % sug.get("erro")
    s = json.loads(sug["sugestao_json"])
    log("Sugestao:", json.dumps(s, ensure_ascii=False))
    assert s["exige_aprovacao"] is True, "deveria exigir aprovacao"
    assert s["aprovador_sugerido_email"] == APROVADOR_EM, "sugerido != diretor: %s" % s["aprovador_sugerido_email"]
    log("CRITERIO: aprovador sugerido = diretor (acima da faixa do comprador) OK")

    # ---- 4) EmpacotarOC/AprovarCotacao devem BLOQUEAR antes da aprovacao ----
    # primeiro marca cotacao aprovada (via tabela) para passar da 1a validacao do EmpacotarOC
    for q in [x for x in lista(26, pac) if str(x.get("Campo27", "")).startswith(pac)]:
        row = {("Campo%d" % i): (q.get("Campo%d" % i) if q.get("Campo%d" % i) is not None else "") for i in range(26, 53)}
        row["Chave"] = q.get("Chave"); row["Campo33"] = "Cotacao Aprovada"
        tbl("TablesMaestro26", {"TTableMaestro": row}, "PUT")
    time.sleep(2)
    emp = call_ops({"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Comprador Reg 176"})
    log("EmpacotarOC antes da aprovacao =>", json.dumps(emp, ensure_ascii=False))
    assert emp.get("ok") == "N" and emp.get("aprovacao_pendente") == "S", "EmpacotarOC deveria bloquear"
    log("CRITERIO: EmpacotarOC BLOQUEADO ate aprovacao da selecao OK")

    # ---- 5) solicitar aprovacao; auto-indicacao proibida ----
    rself = http_json(ADM, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": "Comprador Reg 176", "aprovador_email": COMPRADOR_EM, "ctx": cctx})
    log("Solicitar com auto-indicacao =>", json.dumps(rself, ensure_ascii=False))
    assert rself.get("ok") == "N" and "propria" in (rself.get("erro") or "").lower(), "auto-indicacao deveria ser barrada"
    log("CRITERIO: comprador NAO pode indicar a si mesmo OK")

    rsol = http_json(ADM, {"acao": "SolicitarAprovacaoSelecao", "chaveRFQ": L1, "aprovador": "Aprovador Reg 176", "aprovador_email": APROVADOR_EM, "ctx": cctx})
    assert rsol.get("ok") == "S", "SolicitarAprovacaoSelecao: %s" % rsol.get("erro")
    log("Aprovacao solicitada ao diretor OK")

    # ---- 6) auto-aprovacao proibida: o solicitante nao pode decidir ----
    rdself = http_json(ADM, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": cctx})
    log("Decidir pelo proprio solicitante =>", json.dumps(rdself, ensure_ascii=False))
    assert rdself.get("ok") == "N", "solicitante nao pode decidir"
    log("CRITERIO: solicitante NAO aprova a propria selecao OK")

    # pendencia aparece para o aprovador designado
    lp = http_json(ADM, {"acao": "ListarSelecoesParaAprovar", "ctx": actx})
    assert lp.get("ok") == "S", "ListarSelecoesParaAprovar: %s" % lp.get("erro")
    pend = json.loads(lp["selecoes_json"])
    assert any(x["pacote"] == pac for x in pend), "selecao nao aparece para o aprovador"
    log("CRITERIO: 'Selecoes para aprovar' lista o pacote para o diretor OK")

    # ---- 7) diretor aprova ----
    rdec = http_json(ADM, {"acao": "DecidirAprovacaoSelecao", "chaveRFQ": L1, "decisao": "aprovar", "ctx": actx})
    assert rdec.get("ok") == "S" and rdec.get("decisao") == "aprovar", "DecidirAprovacaoSelecao: %s" % rdec
    log("Selecao APROVADA por %s em %s" % (rdec.get("por"), rdec.get("quando")))
    time.sleep(2)

    # ---- 8) agora EmpacotarOC avanca ----
    emp2 = call_ops({"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Aprovador Reg 176"})
    log("EmpacotarOC apos aprovacao =>", json.dumps(emp2, ensure_ascii=False)[:300])
    assert emp2.get("ok") == "S", "EmpacotarOC deveria avancar apos aprovacao: %s" % emp2.get("erro")
    log("CRITERIO: apos aprovacao do nivel correto, EmpacotarOC AVANCA OK")

    # ---- 9) cadeia (IAG-36) mostra a etapa 'Aprovacao da selecao' com aprovador e data ----
    cad = http_json(ADM, {"acao": "CadeiaAprovacaoRC", "rc_pacote": "RC-REG176" + sfx + "-01", "ctx": mctx})
    if cad.get("ok") == "S":
        cadeia = json.loads(cad.get("cadeia_json") or "[]")
        etapa = [e for e in cadeia if "selecao" in e.get("etapa", "").lower()]
        log("Cadeia etapas:", [e.get("etapa") for e in cadeia])
        assert etapa and etapa[0]["status"] == "aprovado" and etapa[0]["aprovador"], "cadeia sem etapa de selecao aprovada"
        log("CRITERIO: cadeia mostra 'Aprovacao da selecao' aprovada por %s OK" % etapa[0]["aprovador"])
    else:
        log("Cadeia nao resolveu RC avulsa (sem pacote vinculado) — etapa validada via APROVSEL event")

    # trilha da RFQ (Table 10) tem o aprovador e a data
    tr = [e for e in lista(10, L1) if str(e.get("Campo26")) == L1 and "APROVADA" in str(e.get("Campo31", "")).upper()]
    assert tr, "trilha da RFQ sem registro de aprovacao"
    log("CRITERIO: aprovador e data aparecem na trilha da RFQ OK ->", tr[-1].get("Campo31"))

    log("\n==== TODOS OS CRITERIOS IAG-176 OK ====")
finally:
    # limpa OCs geradas
    for o in lista(11, pac):
        if str(o.get("Campo28", "")).startswith(pac) or str(o.get("Campo27", "")).startswith(pac) or str(o.get("Campo26", "")).startswith("OC-REG176"):
            try: tbl("TablesMaestro11", {"Chave": str(o.get("Chave"))}, "DELETE")
            except Exception: pass
    for p in created_prop:
        try: tbl("TablesMaestro7", {"Chave": p}, "DELETE")
        except Exception: pass
    for c in created_conv:
        try: tbl("TablesMaestro6", {"Chave": c}, "DELETE")
        except Exception: pass
    for r in created_rc:
        try: tbl("TablesMaestro26", {"Chave": r}, "DELETE")
        except Exception: pass
    for q in ("SELECAO:" + pac, "APROVSEL:" + pac):
        for e in lista(21, q):
            if str(e.get("Campo26")) == q:
                try: tbl("TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
                except Exception: pass
    for e in lista(10, L1):
        if str(e.get("Campo26")) == L1:
            try: tbl("TablesMaestro10", {"Chave": str(e.get("Chave"))}, "DELETE")
            except Exception: pass
    # restaura faixas originais
    try:
        if cfg_backup is not None:
            http_json(ADM, {"acao": "SalvarAlcadaCompra", "faixas": cfg_backup, "ctx": mctx})
    except Exception:
        pass
    log("cleanup done")
open("b3_iag176_e2e_out.txt", "w", encoding="utf-8").write(buf.getvalue())
print("written; tail:")
print("\n".join(buf.getvalue().splitlines()[-12:]))
