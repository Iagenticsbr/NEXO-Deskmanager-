"""Simula (offline, sem enviar nada) o b64 final do Fluxo do 8238 ao externalizar
diferentes pecas, para escolher o conjunto minimo que faz caber < 95000 b64
(margem de seguranca abaixo do teto observado ~101k).
"""
import json, urllib.parse, base64, copy

fluxo = json.load(open("_8238_live/_fluxo_full.json", encoding="utf-8"))

def b64len(obj):
    fj = json.dumps(obj, ensure_ascii=False)
    return len(base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode())

print("ATUAL b64 =", b64len(fluxo))

def simula(remover_consts=(), esvaziar_blocos=()):
    f = copy.deepcopy(fluxo)
    for c in f.get("constants", []):
        if c.get("key") in remover_consts:
            c["value"] = ""  # externalizado -> vira referencia curta (aprox. vazio)
    for b in f.get("config", []):
        if b.get("name") in esvaziar_blocos:
            b["jsonata"] = ""  # externalizado
    return b64len(f)

print("sem CST_FORM_TEMPLATE_LZSS            =", simula(remover_consts=("CST_FORM_TEMPLATE_LZSS",)))
print("sem PARSE_App                          =", simula(esvaziar_blocos=("PARSE_App",)))
print("sem template + PARSE_External_MiniApp  =", simula(remover_consts=("CST_FORM_TEMPLATE_LZSS",), esvaziar_blocos=("PARSE_External_MiniApp",)))
print("sem template + PARSE_App               =", simula(remover_consts=("CST_FORM_TEMPLATE_LZSS",), esvaziar_blocos=("PARSE_App",)))
print("sem template+PARSE_App+External+Mini   =", simula(remover_consts=("CST_FORM_TEMPLATE_LZSS",), esvaziar_blocos=("PARSE_App","PARSE_External_MiniApp","PARSE_MiniApp")))
