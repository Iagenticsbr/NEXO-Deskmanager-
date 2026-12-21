# -*- coding: utf-8 -*-
"""IAG-313, so leitura: baixa os Maestros do fluxo no hmg e lista quais acoes pedem o codigo por e-mail
(trava R65-P1, _nxp1_gate). Nivel em MAIUSCULA = gravacao com codigo; minuscula = leitura (so sessao)."""
import os, re, json, urllib.parse, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
B = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg.supervisor"
env = dict(l.strip().split("=", 1) for l in open(B, encoding="utf-8") if "=" in l and not l.startswith("#"))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]},
                    json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
out = open(os.path.join(AQUI, "_travas.txt"), "w", encoding="utf-8")
for ch in ("8531", "8536", "8537", "8538", "8545"):
    corpo = urllib.parse.urlencode({"Dados": json.dumps({"Chave": ch}), "Origem": "Construtor", "App": "Ticket"})
    d = requests.post("https://iagenticshmg.desk.ms/Maestro", data=corpo, headers=H, timeout=180).json()
    fl = json.loads(d["TMaestro"]["Fluxo"])
    os.makedirs(os.path.join(AQUI, "live_iag313", ch), exist_ok=True)
    regras = set()
    com_gate = 0
    for b in fl["config"]:
        j = b.get("jsonata") or ""
        if not j:
            continue
        open(os.path.join(AQUI, "live_iag313", ch, b["name"] + ".txt"), "w", encoding="utf-8").write(j)
        if "_nxp1_gate" in j:
            com_gate += 1
        for m in re.finditer(r"_nxp1_gate\(memoria,[^{]*(\{[^}]*\})", j):
            regras.update(re.findall(r'"(\w+)"\s*:\s*"(\w)"', m.group(1)))
    grav = sorted(a for a, n in regras if n.isupper())
    print(ch, d["TMaestro"]["Nome"], "| blocos com trava:", com_gate, "| acoes com codigo:", len(grav), grav, file=out, flush=True)
print("FIM", file=out, flush=True)
