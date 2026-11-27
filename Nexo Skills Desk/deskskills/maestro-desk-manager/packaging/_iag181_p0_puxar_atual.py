"""IAG-181 - passo 0: puxar o estado ATUAL (producao) dos Maestros 8195 e
8451, para trabalhar sobre a versao real (pos IAG-171/BUGN), nao sobre
extracts antigos em disco.

Salva:
  _iag181_8195_atual.json  (fluxo completo do 8195)
  _iag181_8451_atual.json  (fluxo completo do 8451)
  _iag181_8195_blocos.txt  (lista de nomes de blocos do 8195)
  _iag181_8451_blocos.txt  (lista de nomes de blocos do 8451)
  _iag181_8195_page_html.html (bloco PARSE_Page_Html extraido, p/ leitura)
"""
import json
from _dm_conn import login, api_post, HOST_ENV

t = login()

for chave in ("8195", "8451"):
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    fluxo = json.loads(d["TMaestro"]["Fluxo"])
    with open("_iag181_%s_atual.json" % chave, "w", encoding="utf-8") as f:
        json.dump(fluxo, f, ensure_ascii=False, indent=2)
    nomes = [b.get("name") for b in fluxo["config"]]
    with open("_iag181_%s_blocos.txt" % chave, "w", encoding="utf-8") as f:
        f.write("\n".join(nomes))
    print(chave, "-> blocos:", len(nomes))
    if chave == "8195":
        ph = next((b for b in fluxo["config"] if b["name"] == "PARSE_Page_Html"), None)
        if ph:
            # o html costuma estar dentro do jsonata, como string Python
            with open("_iag181_8195_page_html_jsonata.txt", "w", encoding="utf-8") as f:
                f.write(ph.get("jsonata", ""))
            print("PARSE_Page_Html salvo (%d chars)" % len(ph.get("jsonata", "")))
