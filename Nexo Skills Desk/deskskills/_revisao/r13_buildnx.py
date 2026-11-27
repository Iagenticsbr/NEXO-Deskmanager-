# -*- coding: utf-8 -*-
"""R13 - Emula o build_nx PUBLICADO do 8238 (somente leitura) para operadores reais e mostra perfis/telas entregues (sem imprimir segredos).
Tambem varre os backups para ver em que versao o 'exige' perdeu/ganhou telas."""
import sys, re, json, base64, glob, os
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests

d, f, tok = dd.pull("8238")
by = {b["name"]: b for b in f["config"]}
C = {c["key"]: c["value"] for c in f["constants"]}
# PARSE_Config -> dict
src = by["PARSE_Config"]["jsonata"]
for k, v in C.items():
    src = src.replace("{{%s}}" % k, json.dumps(v))
try:
    cfgd = json.loads(src)
except Exception as e:
    print("PARSE_Config nao e JSON puro:", str(e)[:80]); print(src[:300]); sys.exit(1)
print("chaves do PARSE_Config:", sorted(cfgd.keys()))
code = by["PARSE_MiniApp"]["jsonata"]
# exige publicado
m = re.search(r'exige = (\{.*?\})', code)
print("exige publicado:", m.group(1) if m else "?")
frames = json.loads(base64.b64decode(cfgd.get("nx_frames_b64")).decode())
print("telas em CST_NX_FRAMES_B64:", sorted(frames))
H = {"Authorization": tok, "Content-Type": "application/json"}
ops = requests.post("https://api.desk.ms/Operadores/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on", "Nome": "on"}, "Ordem": []}, timeout=60).json().get("root", [])
print("operadores ativos:", len(ops))
def emular(opid):
    g = {"memoria": {"PARSE_Config": cfgd, "CRON_comprai_auth": {"access_token": tok}, "BEGIN_init": {"operador_cod": str(opid)}}}
    cut = code.split("response=build_miniapp_form(memoria)")[0]
    cut = cut.split("\n", 1)[1]
    exec(cut, g)
    return g["build_nx"](g["memoria"])
res = []
for o in ops[:40]:
    try:
        nx = emular(o.get("Chave"))
    except Exception as e:
        print(o.get("Chave"), "erro", str(e)[:60]); continue
    res.append((o.get("Chave"), nx["email"], nx["perfis"], sorted(nx["frames"])))
    print("op %-4s %-38s perfis=%s telas=%s" % (o.get("Chave"), nx["email"], nx["perfis"], sorted(nx["frames"])))
# backups: exige por versao
print("\n== evolucao do 'exige' nos backups do 8238 ==")
for p in sorted(glob.glob(r"backups\*8238*\maestro-8238-pre.json")):
    try:
        j = json.load(open(p, encoding="utf-8"))
        fl = json.loads(j["TMaestro"]["Fluxo"])
        mc = [b for b in fl["config"] if b["name"] == "PARSE_MiniApp"][0]["jsonata"]
        mm = re.search(r'exige = \{(.*?)\}', mc)
        ks = re.findall(r'"(\w+)":', mm.group(1)) if mm else []
        print(os.path.basename(os.path.dirname(p))[:48], "| exige:", ",".join(ks))
    except Exception as e:
        print(p[-40:], "erro", str(e)[:40])
