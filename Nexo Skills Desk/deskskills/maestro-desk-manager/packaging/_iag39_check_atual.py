"""Verificacao rapida (so leitura): o Maestro 8238 (NEXO) atual, ao vivo, tem
os textos de aprovacao/reprovacao/edicao da RC pedidos pela IAG-39, ou so a
mensagem de criacao (ja confirmada em 28/09)?
"""
import json, re
from _dm_conn import login, api_post, HOST_ENV

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
consts = {c["key"]: c.get("value", "") for c in fluxo.get("constants", [])}

alvo = consts.get("CST_FORM_TEMPLATE_LZSS", "")
print("CST_FORM_TEMPLATE_LZSS presente, len=", len(alvo))

# tambem procura nos blocos de config (jsonata) por essas strings, caso estejam em outro lugar
termos = ["aprovada", "reprovada", "atualizada", "Resquisi"]
todo_fluxo_str = json.dumps(fluxo, ensure_ascii=False)
for termo in termos:
    print(termo, "->", "presente" if termo in todo_fluxo_str else "AUSENTE", "no JSON bruto do fluxo (fora do template comprimido)")

# decodifica o template LZSS para ver as mensagens reais (reaproveita o _lzss.py local)
from _lzss import decode_template
try:
    html_decod = decode_template(alvo)
    m = re.search(r"const MSG=\{[^}]*\}", html_decod)
    print("\nBloco MSG decodificado do template vivo:")
    print(m.group(0) if m else "(nao encontrado)")
except Exception as e:
    print("Falha ao decodificar template:", e)
