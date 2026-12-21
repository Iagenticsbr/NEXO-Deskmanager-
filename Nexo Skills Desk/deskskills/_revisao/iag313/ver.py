# -*- coding: utf-8 -*-
"""IAG-313 manual, so leitura: mostra o que esta gravado no Desk para um codigo (RC, pacote ou RFQ).
uso: python ver.py <codigo> [tables, ex.: 1,21,26]  -> grava _ver.txt"""
import os, sys, json, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
B = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg.supervisor"
env = dict(l.strip().split("=", 1) for l in open(B, encoding="utf-8") if "=" in l and not l.startswith("#"))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
COD = sys.argv[1]
TABS = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "1,21,26,25,6,7,10,11").split(",")]
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]},
                    json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/json"}
NOMES = {"1": {"26": "RC", "27": "item", "28": "qtd", "29": "urgencia", "30": "valor", "31": "cc", "32": "solicitante", "33": "status",
               "34": "data", "37": "categoria", "42": "aprovador", "51": "email", "52": "pacote"}}
out = open(os.path.join(AQUI, "_ver.txt"), "w", encoding="utf-8")
for t in TABS:
    rows = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % t, headers=H, json={"Pesquisa": COD, "Ativo": "1"}, timeout=90).json().get("root") or []
    rows = [r for r in rows if COD in json.dumps(r, ensure_ascii=False)]
    print("== T%d: %d linha(s)" % (t, len(rows)), file=out)
    for r in rows[:15]:
        nm = NOMES.get(str(t), {})
        d = {nm.get(k[5:], k): str(v)[:60] for k, v in r.items() if k.startswith("Campo") and str(v).strip() not in ("", "0")}
        print("  Chave %s %s" % (r.get("Chave"), json.dumps(d, ensure_ascii=False)[:600]), file=out)
out.close()
print(open(os.path.join(AQUI, "_ver.txt"), encoding="utf-8").read())
