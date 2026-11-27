import json, urllib.request, ssl, time, sys, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
OPS = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8495.EHY65WzBa5iMJRYuTgpdE4sAZcUsj3ihntQlI0bNSDpFck9qhyx6ujVLy4G8QbU7"
CTX = ssl.create_default_context(); TOK = login()
def call(p, t=170):
    r = urllib.request.Request(OPS, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(r, context=CTX, timeout=t).read().decode("utf-8", "replace"))
def tbl(path, p, m="POST"):
    H = {"Authorization": TOK, "Content-Type": "application/json"}
    rq = urllib.request.Request("https://api.desk.ms/" + path, data=json.dumps(p).encode(), headers=H, method=m)
    return urllib.request.urlopen(rq, context=CTX, timeout=60).read().decode("utf-8", "replace")
def lista(tid, q=""): return json.loads(tbl("TablesMaestro%d/lista" % tid, {"Pesquisa": q, "Ativo": "1"})).get("root") or []
buf = io.StringIO()
def log(*a): buf.write(" ".join(str(x) for x in a) + "\n")

sfx = hex(int(time.time()))[2:].upper()[:8]
pac = "RFQ-REGOC" + sfx; L1 = pac + "-01"; L2 = pac + "-02"
rc = []; pr = []; cv = []; ocs_gen = []
try:
    rc.append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": "RC-REGOC" + sfx + "-01", "Campo27": L1, "Campo28": "[TESTE REG] Notebook", "Campo29": "100", "Campo31": "500000.00", "Campo33": "Cotacao Aprovada", "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
    rc.append(tbl("TablesMaestro26", {"TTableMaestro": {"Chave": "", "Campo26": "RC-REGOC" + sfx + "-01", "Campo27": L2, "Campo28": "[TESTE REG] Monitor", "Campo29": "10", "Campo31": "20000.00", "Campo33": "Cotacao Aprovada", "Campo34": "Comprador Reg", "Campo38": "Informatica", "Campo35": time.strftime("%Y-%m-%d %H:%M:%S")}}, "PUT").strip().strip('"'))
    cA1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn A", "Campo32": "a@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cB1 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo31": "[TESTE REG] Forn B", "Campo32": "b@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cA2 = tbl("TablesMaestro6", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo31": "[TESTE REG] Forn A", "Campo32": "a@teste.local", "Campo34": "respondido"}}, "PUT").strip().strip('"')
    cv += [cA1, cB1, cA2]
    pr.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cA1, "Campo28": "[TESTE REG] Forn A", "Campo34": "5000.00", "Campo29": "15", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    pr.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L1, "Campo27": cB1, "Campo28": "[TESTE REG] Forn B", "Campo34": "5200.00", "Campo29": "10", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    pr.append(tbl("TablesMaestro7", {"TTableMaestro": {"Chave": "", "Campo26": L2, "Campo27": cA2, "Campo28": "[TESTE REG] Forn A", "Campo34": "2000.00", "Campo29": "20", "Campo30": "30 dias", "Campo33": "Enviada"}}, "PUT").strip().strip('"'))
    time.sleep(3)
    sel = [{"codigo": L1, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 60}, {"fornecedor": "[TESTE REG] Forn B", "qtd": 40}]},
           {"codigo": L2, "divisoes": [{"fornecedor": "[TESTE REG] Forn A", "qtd": 10}]}]
    rc_sel = call({"acao": "SalvarSelecao", "chaveRFQ": L1, "selecao": sel, "concluir": "S", "autor": "Comprador Reg"})
    log("Concluir selecao =>", json.dumps(rc_sel, ensure_ascii=False))
    assert rc_sel.get("ok") == "S"
    e = call({"acao": "EmpacotarOC", "chaveRFQ": L1, "aprovador": "Comprador Reg"})
    log("EmpacotarOC =>", json.dumps(e, ensure_ascii=False))
    assert e.get("ok") == "S" and e.get("por_selecao") == "S", "nao usou selecao"
    time.sleep(2)
    gen = [o for o in lista(11, pac) if str(o.get("Campo28")) == pac or str(o.get("Campo27", "")).startswith(pac)]
    for o in gen: ocs_gen.append(str(o.get("Chave")))
    log("OCs geradas:", len(gen))
    for o in gen:
        p = json.loads(o.get("Campo39") or "{}")
        log("  OC %s forn=%s total=%s itens=%s" % (o.get("Campo26"), o.get("Campo31"), o.get("Campo41"), [(i.get("rfq"), i.get("quantidade"), i.get("preco_unit")) for i in p.get("itens", [])]))
    totA = sum(float(o.get("Campo41") or 0) for o in gen if o.get("Campo31") == "[TESTE REG] Forn A")
    totB = sum(float(o.get("Campo41") or 0) for o in gen if o.get("Campo31") == "[TESTE REG] Forn B")
    log("Total Forn A=%s (esperado 320000) Forn B=%s (esperado 208000)" % (totA, totB))
    assert abs(totA - 320000) < 1 and abs(totB - 208000) < 1, "totais por fornecedor errados"
    assert len({o.get("Campo31") for o in gen}) == 2, "nao gerou OC por fornecedor vencedor"
    log("\n==== OC POR FORNECEDOR VENCEDOR (IAG-175) OK ====")
finally:
    for k in ocs_gen:
        try: tbl("TablesMaestro11", {"Chave": k}, "DELETE")
        except Exception: pass
    for p in pr:
        try: tbl("TablesMaestro7", {"Chave": p}, "DELETE")
        except Exception: pass
    for c in cv:
        try: tbl("TablesMaestro6", {"Chave": c}, "DELETE")
        except Exception: pass
    for r in rc:
        try: tbl("TablesMaestro26", {"Chave": r}, "DELETE")
        except Exception: pass
    for q in ("SELECAO:" + pac, "AJUSTEPRECO:" + pac):
        for ev in lista(21, q):
            if str(ev.get("Campo26")) == q:
                try: tbl("TablesMaestro21", {"Chave": str(ev.get("Chave"))}, "DELETE")
                except Exception: pass
    for ln in (L1, L2):
        for ev in lista(10, ln):
            if str(ev.get("Campo26")) == ln:
                try: tbl("TablesMaestro10", {"Chave": str(ev.get("Chave"))}, "DELETE")
                except Exception: pass
    log("cleanup done")
open("b2_test_oc_out.txt", "w", encoding="utf-8").write(buf.getvalue())
print("written")
