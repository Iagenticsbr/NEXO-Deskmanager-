# -*- coding: utf-8 -*-
"""SO LEITURA: campos que o portal manda ao NEXO, table de perfis no cvhhmg e se algum dos 38 tem PERFIL."""
import sys, json, re, os, base64, urllib.parse, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(AQUI, "maestro-98272.json"), encoding="utf-8"))
f = d["TMaestro"]["Fluxo"]
try: f = json.loads(f)
except Exception: f = json.loads(urllib.parse.unquote(base64.b64decode(f).decode()))
s = json.dumps(f, ensure_ascii=False).replace('\\"', '"')
print("begin campos:", sorted(set(re.findall(r'begin\.get\("(\w+)"', s))))
print("tables referenciadas no NEXO:", sorted(set(re.findall(r"TablesMaestro\d+", s))))
m = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))["mapa"]["tables"]
print("mapa tables:", json.dumps(m, ensure_ascii=False)[:800])
for mm in re.finditer("PerfilAcesso", s):
    print("CTX PERFIL:", s[max(0, mm.start() - 400):mm.start() + 50]); break
est = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))["estado"]["tables"]
t21 = (est.get("000021") or {}).get("numero_destino"); print("T21 ->", t21, (est.get("000021") or {}).get("titulo"))
m = {"000021": {"numero_destino": t21}}
for k, v in sorted(m.items()):
    print(" ", k, "->", v.get("chave_destino"), v.get("titulo"))
print("perfil refs no NEXO:", len(re.findall(r"PERFIL:", s)), "| PerfilAcesso:", len(re.findall("PerfilAcesso", s)))
A = Amb("cvhhmg"); A.login()
pessoas = json.load(open(os.path.join(AQUI, "sonda2.json"), encoding="utf-8"))["pessoas"]
emails = {p["email"] for p in pessoas}
t21 = m.get("000021", {}).get("numero_destino")
if t21:
    r = requests.post("https://api.desk.ms/TablesMaestro%s/lista" % t21, headers={"Authorization": A.tok, "Content-Type": "application/json"}, json={"Pesquisa": "PERFIL:", "Ativo": "1"}, timeout=60).json()
    rows = r.get("root") or []
    print("Table", t21, "linhas PERFIL:", len(rows), "| dos 38:", [x.get("Campo26") for x in rows if str(x.get("Campo26", "")).replace("PERFIL:", "").lower() in emails])
