import json, urllib.request, ssl, time, sys, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post

OPS = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8495.EHY65WzBa5iMJRYuTgpdE4sAZcUsj3ihntQlI0bNSDpFck9qhyx6ujVLy4G8QbU7"
CTX = ssl.create_default_context()
TOK = login()
def call(payload, t=170):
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

sfx = hex(int(time.time()))[2:].upper()[:8]
pac = "RFQ-REGB2" + sfx
L1 = pac + "-01"; L2 = pac + "-02"
created_rc = []; created_prop = []; created_conv = []
try:
    created_rc.append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": "RC-REGB2" + sfx + "-01", "Campo27": L1,
        "Campo28": "[TESTE REG] Notebook", "Campo29": "100", "Campo31": "500000.00", "Campo33": "Aguardando propostas",
        "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
    created_rc.append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": "RC-REGB2" + sfx + "-01", "Campo27": L2,
        "Campo28": "[TESTE REG] Monitor", "Campo29": "10", "Campo31": "20000.00", "Campo33": "Aguardando propostas",
        "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
    cA1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn A", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cB1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn B", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cA2 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo31": "[TESTE REG] Forn A", "Campo32": "", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    created_conv += [cA1, cB1, cA2]
    created_prop.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cA1, "Campo28": "[TESTE REG] Forn A", "Campo34": "5000.00", "Campo29": "15", "Campo30": "30 dias", "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    created_prop.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cB1, "Campo28": "[TESTE REG] Forn B", "Campo34": "5200.00", "Campo29": "10", "Campo30": "30 dias", "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    created_prop.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo27": cA2, "Campo28": "[TESTE REG] Forn A", "Campo34": "2000.00", "Campo29": "20", "Campo30": "30 dias", "Campo32": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    time.sleep(3)

    m = json.loads(call({"acao": "MapaMatriz", "chaveRFQ": L1})["matriz_json"])
    log("MATRIZ fornecedores:", [f["nome"] for f in m["fornecedores"]], "| itens:", len(m["itens"]))
    for it in m["itens"]:
        log("  ", it["codigo"], it["item"], "qtd", it["qtd"], "cotados", it["cotados"], "melhor_preco", it["melhor_preco_forn"])
    log("  total_por_forn:", m["total_por_fornecedor"])
    propsA = [c for it in m["itens"] if it["codigo"] == L1 for c in it["celulas"] if c["fornecedor"] == "[TESTE REG] Forn A" and c.get("cotado")]
    chA1 = propsA[0]["chave_proposta"]

    sel = [
        {"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 60}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]},
        {"codigo": L2, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 10}]},
    ]
    r = call({"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador Reg"})
    log("\nSalvarSelecao 60/40 =>", json.dumps(r, ensure_ascii=False))
    esperado = 60*5000 + 40*5200 + 10*2000
    assert r.get("ok") == "S", "SalvarSelecao falhou"
    assert abs(float(r["total_geral"]) - esperado) < 0.01, "total %s != %s" % (r["total_geral"], esperado)
    log("CRITERIO 60/40 total_geral=%s (esperado %s) OK" % (r["total_geral"], esperado))
    log("  total_por_fornecedor:", r["total_por_fornecedor"])

    bad = [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 50}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]}]
    rb = call({"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": bad, "autor": "Comprador Reg"})
    log("\nSalvarSelecao soma errada (90/100) =>", json.dumps(rb, ensure_ascii=False))
    assert rb.get("ok") == "N" and "soma" in (rb.get("erro") or "").lower()
    log("REJEICAO de soma invalida OK")

    bad2 = [{"codigo": L2, "divisoes": [{"fornecedor": "[TESTE REG] Forn B", "qtd": 10}]}]
    rb2 = call({"acao": "SalvarSelecao", "chaveRFQ": L2, "selecao": bad2, "autor": "Comprador Reg"})
    log("SalvarSelecao forn parcial em L2 =>", json.dumps(rb2, ensure_ascii=False))
    assert rb2.get("ok") == "N" and "cotou" in (rb2.get("erro") or "").lower()
    log("REJEICAO de fornecedor parcial OK")

    rc = call({"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "autor": "Comprador Reg", "concluir": "S"})
    log("\nConcluir =>", json.dumps(rc, ensure_ascii=False))
    assert rc.get("ok") == "S" and rc.get("estado") == "em aprovacao"
    gs = json.loads(call({"acao": "GetSelecao", "chaveRFQ": L1})["selecao_json"])
    log("GetSelecao estado:", gs["estado"], "| concluida:", gs["selecao"]["concluida"])
    assert gs["estado"] == "em aprovacao" and gs["selecao"]["concluida"] is True
    evs = [e for e in lista(21, "SELECAO:" + pac) if str(e.get("Campo26")) == "SELECAO:" + pac]
    assert any(str(e.get("Campo27")) == "SelecaoConcluida" for e in evs)
    log("Evento SelecaoConcluida (gancho IAG-176) presente OK")

    status_antes = [p for p in lista(7, pac) if str(p.get("Chave")) == chA1][0].get("Campo33")
    ra = call({"acao": "SolicitarAjustePreco", "chaveRFQ": L1, "chaveProposta": chA1, "precoNegociado": "4800.00", "motivo": "Volume alto", "autor": "Comprador Reg"})
    log("\nSolicitarAjustePreco =>", json.dumps(ra, ensure_ascii=False))
    assert ra.get("ok") == "S"
    time.sleep(2)
    status_depois = [p for p in lista(7, pac) if str(p.get("Chave")) == chA1][0].get("Campo33")
    log("status proposta antes=%s depois=%s" % (status_antes, status_depois))
    assert status_antes == status_depois, "status da proposta MUDOU"
    aj = [e for e in lista(21, "AJUSTEPRECO:" + pac) if str(e.get("Campo26")) == "AJUSTEPRECO:" + pac]
    assert any(str(e.get("Campo27")) == "AjustePrecoSolicitado" for e in aj)
    log("CRITERIO ajuste registrado sem mudar status OK (email_enviado=%s)" % ra.get("email_enviado"))
    log("\n==== TODOS OS CRITERIOS IAG-175 OK ====")
finally:
    for p in created_prop:
        try: tbl("TablesMaestro7", {"Chave": p}, "DELETE")
        except Exception: pass
    for c in created_conv:
        try: tbl("TablesMaestro6", {"Chave": c}, "DELETE")
        except Exception: pass
    for r in created_rc:
        try: tbl("TablesMaestro26", {"Chave": r}, "DELETE")
        except Exception: pass
    for q in ("SELECAO:" + pac, "AJUSTEPRECO:" + pac):
        for e in lista(21, q):
            if str(e.get("Campo26")) == q:
                try: tbl("TablesMaestro21", {"Chave": str(e.get("Chave"))}, "DELETE")
                except Exception: pass
    for ln in (L1, L2):
        for e in lista(10, ln):
            if str(e.get("Campo26")) == ln:
                try: tbl("TablesMaestro10", {"Chave": str(e.get("Chave"))}, "DELETE")
                except Exception: pass
    log("cleanup done")
open("b2_test_sel_out.txt", "w", encoding="utf-8").write(buf.getvalue())
print("written")
