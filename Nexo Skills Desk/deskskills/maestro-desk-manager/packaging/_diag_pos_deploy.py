"""Diagnostico pos-deploy IAG-39: le o 8238 ao vivo e compara a constante gravada
com (a) o template novo que quisemos gravar e (b) o template antigo do backup.
Mostra se o deploy pegou, nao pegou, ou se o servidor normalizou o valor.
Nao imprime segredos.
"""
import json, glob
from _dm_conn import login, api_post, HOST_ENV
from _lzss import compress, decode_template

token = login()
raw = api_post(token, "/Maestro", {"Chave": "8238"},
               extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
gravado = next(c.get("value") for c in fluxo["constants"] if c.get("key") == "CST_FORM_TEMPLATE_LZSS")

# template novo que quisemos gravar
novo_html = open("_form_template.html", encoding="utf-8").read()
novo_b64 = compress(novo_html)

# template antigo (do backup pre-deploy mais recente)
bkp = sorted(glob.glob("backups/IAG-39-DEPLOY-*/maestro-8238.json"))[-1]
dbk = json.load(open(bkp, encoding="utf-8"))
fbk = json.loads(dbk["TMaestro"]["Fluxo"])
antigo_b64 = next(c.get("value") for c in fbk["constants"] if c.get("key") == "CST_FORM_TEMPLATE_LZSS")

print("LEN gravado=%d  novo=%d  antigo=%d" % (len(gravado), len(novo_b64), len(antigo_b64)))
print("gravado == novo  ?", gravado == novo_b64)
print("gravado == antigo?", gravado == antigo_b64)

# o que realmente importa: o HTML que o gravado descomprime bate com o HTML novo?
try:
    html_gravado = decode_template(gravado)
    print("HTML(gravado) == HTML(novo) ?", html_gravado == novo_html)
    print("HTML len gravado=%d  novo=%d" % (len(html_gravado), len(novo_html)))
except Exception as e:
    print("ERRO ao descomprimir gravado:", str(e)[:150])

# se difere do novo mas nao e' o antigo, mostrar primeiro ponto de divergencia com o novo
if gravado != novo_b64:
    n = min(len(gravado), len(novo_b64))
    div = next((i for i in range(n) if gravado[i] != novo_b64[i]), n)
    print("PRIMEIRA_DIVERGENCIA_vs_novo no indice", div)
    print("  gravado[%d:%d]=%r" % (div, div+30, gravado[div:div+30]))
    print("  novo   [%d:%d]=%r" % (div, div+30, novo_b64[div:div+30]))
