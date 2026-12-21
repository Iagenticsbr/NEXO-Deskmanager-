# -*- coding: utf-8 -*-
"""So leitura: procura filtro por area nos Maestros do hmg."""
import os, json, re, urllib.parse, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
ENV = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg"
env = dict(l.strip().split("=", 1) for l in open(ENV, encoding="utf-8") if "=" in l and not l.startswith("#"))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]}, json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
o = open(os.path.join(AQUI, "_area.txt"), "w", encoding="utf-8")
pat = re.compile(r"(por [áa]rea|filtro[^\n]{0,30}[áa]rea|[áa]rea[^\n]{0,30}(spend|gasto)|(spend|gasto)[^\n]{0,60}[áa]rea|\"area\"|_area\b|areas?_)", re.I)
for ch in ["8533", "8531", "8538", "8536", "8537", "8543", "8545"]:
    try:
        d = requests.post("https://iagenticshmg.desk.ms/Maestro", data=urllib.parse.urlencode({"Dados": json.dumps({"Chave": ch}), "Origem": "Construtor", "App": "Ticket"}), headers=H, timeout=180).json()
        fl = json.loads(d["TMaestro"]["Fluxo"])
        os.makedirs(os.path.join(AQUI, "live2", ch), exist_ok=True)
        print("==", ch, d["TMaestro"]["Nome"], file=o)
        for b in fl["config"]:
            j = b.get("jsonata") or ""
            if ch != "8545" and j:
                open(os.path.join(AQUI, "live2", ch, b["name"] + ".txt"), "w", encoding="utf-8").write(j)
            ms = [m.group(0) for m in pat.finditer(j)]
            if ms:
                print("  %-36s x%d  %s" % (b["name"], len(ms), " | ".join(sorted(set(ms))[:6])), file=o)
    except Exception as e:
        print("==", ch, "ERRO", str(e)[:100], file=o)
    o.flush()
print("FIM", file=o)
