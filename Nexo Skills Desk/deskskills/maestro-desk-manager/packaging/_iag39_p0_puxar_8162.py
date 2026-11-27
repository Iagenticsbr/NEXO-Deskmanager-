"""IAG-39 - passo 0: puxar estado ATUAL (producao) do Maestro 8162 (Alcada)
para confirmar se ja existe algum toast/mensagem apos aprovar/reprovar a RC,
e localizar o ponto exato de insercao.
"""
import json
from _dm_conn import login, api_post, HOST_ENV

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
with open("_iag39_8162_atual.json", "w", encoding="utf-8") as f:
    json.dump(fluxo, f, ensure_ascii=False, indent=2)
nomes = [b.get("name") for b in fluxo["config"]]
print("Blocos do 8162:", nomes)

ph = next((b for b in fluxo["config"] if b["name"] == "PARSE_Page_Html"), None)
if ph:
    with open("_iag39_8162_page_html.txt", "w", encoding="utf-8") as f:
        f.write(ph.get("jsonata", ""))
    print("PARSE_Page_Html salvo, len=", len(ph.get("jsonata", "")))
    tem_toast_aprovada = "aprovada" in ph["jsonata"].lower()
    tem_toast_reprovada = "reprovada" in ph["jsonata"].lower()
    print("Contem 'aprovada' no HTML/JS:", tem_toast_aprovada)
    print("Contem 'reprovada' no HTML/JS:", tem_toast_reprovada)
