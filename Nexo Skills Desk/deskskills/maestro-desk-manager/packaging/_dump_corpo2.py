import json, glob

def carrega(chave):
    p = sorted(glob.glob("backups/fase-proxima-*/maestro-%s.json" % chave))[-1]
    return json.loads(json.load(open(p, encoding="utf-8"))["TMaestro"]["Fluxo"])

# 8451: achar 'corpo_email =' (a construcao, nao a response)
f = carrega("8451")
src = next(x for x in f["config"] if x["name"] == "PARSE_Provisionar_Fornecedor")["jsonata"]
i = src.find("corpo_email =")
if i < 0:
    i = src.find("corpo_email=")
print("=== 8451 construcao de corpo_email (idx=%d) ===" % i)
print(src[max(0,i-100): i+2400])

# 8495: achar 'responder' no PARSE_EnviarNegociacao
g = carrega("8495")
srcn = next(x for x in g["config"] if x["name"] == "PARSE_EnviarNegociacao")["jsonata"]
j = srcn.lower().find("responder")
print("\n=== 8495 trecho 'responder' (idx=%d) ===" % j)
print(srcn[max(0,j-400): j+300] if j>=0 else "(nao encontrado no PARSE_EnviarNegociacao)")
