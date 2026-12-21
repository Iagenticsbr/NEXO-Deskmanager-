# -*- coding: utf-8 -*-
"""Baixa o Maestro 8531 (RFQ Agent, iagenticshmg) e extrai os blocos em live/. So leitura."""
import os, json, urllib.parse, requests

AQUI = os.path.dirname(os.path.abspath(__file__))
ENV = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg"
env = dict(l.strip().split("=", 1) for l in open(ENV, encoding="utf-8") if "=" in l)
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]},
                    json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
out = os.path.join(AQUI, "live")
os.makedirs(out, exist_ok=True)
for ch in ("8531", "8538"):
    corpo = urllib.parse.urlencode({"Dados": json.dumps({"Chave": ch}), "Origem": "Construtor", "App": "Ticket"})
    d = requests.post("https://iagenticshmg.desk.ms/Maestro", data=corpo, headers=H, timeout=120).json()
    json.dump(d, open(os.path.join(out, "%s_original.json" % ch), "w", encoding="utf-8"), ensure_ascii=False)
    fl = json.loads(d["TMaestro"]["Fluxo"])
    os.makedirs(os.path.join(out, ch), exist_ok=True)
    for b in fl["config"]:
        if b.get("jsonata") and b["name"].startswith("PARSE_") and b["name"] != "PARSE_ConfigNX":
            open(os.path.join(out, ch, b["name"] + ".txt"), "w", encoding="utf-8").write(b["jsonata"])
    print(ch, d["TMaestro"]["Nome"], "| fluxo", len(d["TMaestro"]["Fluxo"]), "| blocos", len(fl["config"]))
