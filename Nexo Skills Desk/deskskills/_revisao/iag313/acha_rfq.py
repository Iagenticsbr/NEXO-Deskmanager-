# -*- coding: utf-8 -*-
"""So leitura: acha RFQs do hmg para testar o PDF: (a) pacote com 2+ itens, (b) proposta com status Vencedora."""
import re, json, collections, requests
B = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg.supervisor"
env = dict(l.strip().split("=", 1) for l in open(B, encoding="utf-8") if "=" in l and not l.startswith("#"))
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]}, json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/json"}
def lst(t):
    return requests.post("https://api.desk.ms/TablesMaestro%d/lista" % t, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=120).json().get("root") or []
t26 = lst(26)
pac = collections.defaultdict(list)
for r in t26:
    c = str(r.get("Campo27") or "")
    m = re.match(r"^(RFQ-.+)-(\d{2})$", c)
    if m:
        pac[m.group(1)].append((c, str(r.get("Campo33"))))
multi = [(k, v) for k, v in pac.items() if len(v) >= 2]
print("pacotes com 2+ itens:", len(multi))
for k, v in multi[:6]:
    print("  ", k, v)
t7 = lst(7)
venc = [r for r in t7 if str(r.get("Campo33", "")).lower() == "vencedora"]
print("propostas Vencedora:", len(venc))
for r in venc[:6]:
    print("  ", r.get("Campo26"), "|", r.get("Campo28"), "|", r.get("Campo34"))
