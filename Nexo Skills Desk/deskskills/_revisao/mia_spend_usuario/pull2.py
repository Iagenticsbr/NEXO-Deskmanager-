# -*- coding: utf-8 -*-
"""So leitura: baixa o 8545 (Central de Compradores, hmg = 8784 do prod) e acha o /spend da MIA."""
import os, json, re, urllib.parse, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
ENV = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg"
env = dict(l.strip().split("=", 1) for l in open(ENV, encoding="utf-8") if "=" in l)
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]}, json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
o = open(os.path.join(AQUI, "_pull2.txt"), "w", encoding="utf-8")
os.makedirs(os.path.join(AQUI, "live2", "8545"), exist_ok=True)
d = requests.post("https://iagenticshmg.desk.ms/Maestro", data=urllib.parse.urlencode({"Dados": json.dumps({"Chave": "8545"}), "Origem": "Construtor", "App": "Ticket"}), headers=H, timeout=180).json()
json.dump(d, open(os.path.join(AQUI, "live2", "8545_original.json"), "w", encoding="utf-8"), ensure_ascii=False)
fl = json.loads(d["TMaestro"]["Fluxo"])
print(d["TMaestro"]["Nome"], "| fluxo", len(d["TMaestro"]["Fluxo"]), "| blocos", len(fl["config"]), file=o)
for b in fl["config"]:
    j = b.get("jsonata") or ""
    if j:
        open(os.path.join(AQUI, "live2", "8545", b["name"] + ".txt"), "w", encoding="utf-8").write(j)
    n = len(re.findall(r"spend", j, re.I))
    if n:
        print("  %-40s %6d chars  spend x%d" % (b["name"], len(j), n), file=o)
print("FIM", file=o)
