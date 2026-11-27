"""Extrai o campo corpoEmail (HTML do convite) de PARSE_Provisionar_Fornecedor (8451)
e busca por indicios de Reply-To / instrucao de resposta em 8451 e 8495.
"""
import json, glob, re

def carrega(chave):
    p = sorted(glob.glob("backups/fase-proxima-*/maestro-%s.json" % chave))[-1]
    return json.loads(json.load(open(p, encoding="utf-8"))["TMaestro"]["Fluxo"])

# 1) corpoEmail do convite: imprimir o trecho do jsonata que monta corpoEmail
fluxo = carrega("8451")
b = next(x for x in fluxo["config"] if x["name"] == "PARSE_Provisionar_Fornecedor")
src = b["jsonata"]
print("=== PARSE_Provisionar_Fornecedor len=%d ===" % len(src))
# achar onde corpoEmail e' montado
idx = src.find("corpoEmail")
print("...trecho ao redor de corpoEmail (idx=%d)..." % idx)
print(src[max(0, idx-200): idx+2600])

# 2) buscar indicios de reply / responder / endereco de captura nos dois
print("\n\n=== BUSCA por reply/responder/desk.ms em 8451 e 8495 ===")
for chave in ["8451", "8495"]:
    f = json.dumps(carrega(chave), ensure_ascii=False)
    for termo in ["reply", "Reply", "responder", "Responder", "@desk.ms", "reply-to", "replyTo", "Reply-To"]:
        n = f.count(termo)
        if n:
            print("  %s | %-12s -> %d" % (chave, termo, n))
