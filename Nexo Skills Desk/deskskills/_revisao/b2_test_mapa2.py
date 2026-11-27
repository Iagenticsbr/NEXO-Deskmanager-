import json, urllib.request, ssl, io
OPS = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8495.EHY65WzBa5iMJRYuTgpdE4sAZcUsj3ihntQlI0bNSDpFck9qhyx6ujVLy4G8QbU7"
CTX = ssl.create_default_context()
def call(payload, t=170):
    req = urllib.request.Request(OPS, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=t).read().decode("utf-8", "replace"))
buf = io.StringIO()
for rfq in ("RFQ-4B92BC3119774040-01", "RFQ-37DC65F6175B46D0-01"):
    buf.write("\n===== MapaMatriz %s =====\n" % rfq)
    r = call({"acao": "MapaMatriz", "chaveRFQ": rfq})
    if r.get("ok") != "S":
        buf.write("ERRO: %s\n" % r.get("erro")); continue
    m = json.loads(r["matriz_json"])
    buf.write("pacote: %s | encerrada: %s | fornecedores: %s\n" % (m["pacote"], m["encerrada"], [f["nome"] for f in m["fornecedores"]]))
    buf.write("itens: %d\n" % len(m["itens"]))
    for it in m["itens"]:
        buf.write("  LINHA %s | %s qtd %s | melhor_preco: %s | melhor_prazo: %s | cotados: %s | forn_unico: %s | ult_compra: %s\n" % (it["codigo"], it["item"], it["qtd"], it["melhor_preco_forn"], it["melhor_prazo_forn"], it["cotados"], it["fornecedor_unico"], it.get("ultima_compra")))
        for c in it["celulas"]:
            if c.get("cotado"):
                buf.write("      %s pu=%s tot=%s prazo=%s cond=%s cf_prazo=%s cf_pag=%s neg=%s\n" % (c["fornecedor"], c["preco_unit"], c["total"], c["prazo"], c["condicao"], c.get("conforme_prazo"), c.get("conforme_pagamento"), c.get("valor_negociado")))
            else:
                buf.write("      %s -- sem cotacao (parcial)\n" % c["fornecedor"])
    buf.write("total_por_fornecedor: %s\n" % m["total_por_fornecedor"])
    ins = m["insights"]
    buf.write("insights fonte: %s | resumo: %s\n" % (ins["fonte"], ins["resumo"][:200]))
    buf.write("  por_linha: %s\n" % json.dumps(ins["por_linha"], ensure_ascii=False))
    buf.write("  outliers: %s\n" % json.dumps(ins["outliers"], ensure_ascii=False))
    buf.write("  riscos: %s\n" % json.dumps(ins["riscos"], ensure_ascii=False))
    if ins.get("combinacao_ia"):
        buf.write("  combinacao_ia: %s\n" % json.dumps(ins["combinacao_ia"], ensure_ascii=False))
    buf.write("GetSelecao: %s\n" % json.dumps(call({"acao": "GetSelecao", "chaveRFQ": rfq}), ensure_ascii=False))
open("b2_test_mapa_out.txt", "w", encoding="utf-8").write(buf.getvalue())
print("written")
