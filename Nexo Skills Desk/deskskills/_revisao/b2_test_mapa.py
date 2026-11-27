import json, urllib.request, ssl
OPS = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8495.EHY65WzBa5iMJRYuTgpdE4sAZcUsj3ihntQlI0bNSDpFck9qhyx6ujVLy4G8QbU7"
CTX = ssl.create_default_context()
def call(payload, t=170):
    req = urllib.request.Request(OPS, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=t).read().decode("utf-8", "replace"))

for rfq in ("RFQ-4B92BC3119774040-01", "RFQ-37DC65F6175B46D0-01"):
    print("\n===== MapaMatriz", rfq, "=====")
    r = call({"acao": "MapaMatriz", "chaveRFQ": rfq})
    if r.get("ok") != "S":
        print("ERRO:", r.get("erro")); continue
    m = json.loads(r["matriz_json"])
    print("pacote:", m["pacote"], "| encerrada:", m["encerrada"], "| fornecedores:", [f["nome"] for f in m["fornecedores"]])
    print("itens:", len(m["itens"]))
    for it in m["itens"]:
        print("  LINHA", it["codigo"], "|", it["item"], "qtd", it["qtd"], "| melhor_preco:", it["melhor_preco_forn"], "| cotados:", it["cotados"], "| forn_unico:", it["fornecedor_unico"])
        for c in it["celulas"]:
            if c.get("cotado"):
                print("     ", c["fornecedor"], "pu", c["preco_unit"], "tot", c["total"], "prazo", c["prazo"], "cond", c["condicao"], "cf_prazo", c.get("conforme_prazo"), "cf_pag", c.get("conforme_pagamento"))
            else:
                print("     ", c["fornecedor"], "-- sem cotacao (parcial)")
    print("total_por_fornecedor:", m["total_por_fornecedor"])
    ins = m["insights"]
    print("insights fonte:", ins["fonte"], "| resumo:", ins["resumo"][:120])
    print("  por_linha:", ins["por_linha"])
    print("  outliers:", ins["outliers"])
    print("  riscos:", ins["riscos"])
    if ins.get("combinacao_ia"):
        print("  combinacao_ia:", ins["combinacao_ia"])
    print("GetSelecao:", call({"acao": "GetSelecao", "chaveRFQ": rfq}))
