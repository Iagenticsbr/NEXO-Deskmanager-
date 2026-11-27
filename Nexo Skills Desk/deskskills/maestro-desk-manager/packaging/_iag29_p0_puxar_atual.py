"""IAG-29 - passo 0: puxar estado ATUAL (producao) do template de formulario
do Maestro 8238 (NEXO) e verificar se ainda existe campo de 'numero de
cotacoes'/'num_cotacoes' e se 'justificativa' esta marcada como obrigatoria.
"""
import json, re
from _dm_conn import login, api_post, HOST_ENV
from _lzss import decode_template

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
with open("_iag29_8238_atual.json", "w", encoding="utf-8") as f:
    json.dump(fluxo, f, ensure_ascii=False, indent=2)

consts = {c["key"]: c.get("value", "") for c in fluxo.get("constants", [])}
html = decode_template(consts.get("CST_FORM_TEMPLATE_LZSS", ""))
with open("_iag29_form_atual.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Template atual decodificado, len=", len(html))

termos = ["num_cotacoes", "numero_cotacoes", "Numero de cota", "Número de cota", "quantidade de cota",
          "cotacoes", "cotações"]
for termo in termos:
    print(termo, "->", "PRESENTE" if termo in html else "ausente")

m = re.search(r'<[^>]*for="justificativa"[^>]*>.*?</textarea>', html, re.S)
print("\nBloco do campo justificativa:")
print(m.group(0) if m else "(nao encontrado)")

print("\nBlocos de Python (back-end) do 8238 que mencionam cotacoes/justificativa:")
for b in fluxo["config"]:
    j = b.get("jsonata", "") or ""
    if "cotacoes" in j.lower() or "justificativa" in j.lower():
        print(" -", b["name"])
