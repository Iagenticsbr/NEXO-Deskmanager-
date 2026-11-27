"""Inspeciona os blocos HTTP de e-mail: lista as CHAVES de cada bloco e imprime
o conteudo dos campos que contem corpo/headers/reply-to. Foco em achar onde
esta o HTML do e-mail e o Reply-To.
"""
import json, glob

def carrega(chave):
    p = sorted(glob.glob("backups/fase-proxima-*/maestro-%s.json" % chave))[-1]
    d = json.load(open(p, encoding="utf-8"))
    return json.loads(d["TMaestro"]["Fluxo"])

def dump_bloco(chave, nome, maxlen=6000):
    fluxo = carrega(chave)
    b = next((x for x in fluxo.get("config", []) if x.get("name") == nome), None)
    if not b:
        print("!! bloco nao encontrado:", chave, nome); return
    print("\n########## %s / %s ##########" % (chave, nome))
    print("CHAVES:", list(b.keys()))
    for k, v in b.items():
        s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        if not s:
            continue
        print("\n---- %s (len=%d) ----" % (k, len(s)))
        print(s[:maxlen])

for nome in ["HTTP_Enviar_Convite_RFQ", "HTTP_Enviar_Copia_Rastreio"]:
    dump_bloco("8451", nome)
for nome in ["HTTP_Email_Negociacao", "PARSE_EnviarNegociacao"]:
    dump_bloco("8495", nome)
