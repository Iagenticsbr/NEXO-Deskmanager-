"""IAG-31 - passo 0: puxar estado atual do 8238 (formulario de abertura da RC)
e investigar o campo 'aprovador' e a 'aprovacao por categoria' existentes.
"""
import json, re
from _dm_conn import login, api_post, HOST_ENV
from _lzss import decode_template

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
with open("_iag31_8238_atual.json", "w", encoding="utf-8") as f:
    json.dump(fluxo, f, ensure_ascii=False, indent=2)

consts = {c["key"]: c.get("value", "") for c in fluxo.get("constants", [])}
html = decode_template(consts.get("CST_FORM_TEMPLATE_LZSS", ""))
with open("_iag31_form_atual.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Template atual decodificado, len=", len(html))

m = re.search(r'<[^>]*for="aprovador"[^>]*>.*?</(?:input|select)[^>]*>', html, re.S)
print("\nBloco do campo aprovador no HTML:")
print(m.group(0) if m else "(nao encontrado -- buscando so a label)")
idx = html.find('for="aprovador"')
print(html[max(0,idx-50):idx+300] if idx >= 0 else "nao encontrado")
