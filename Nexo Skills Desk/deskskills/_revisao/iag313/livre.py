# -*- coding: utf-8 -*-
"""IAG-313, so leitura: ha outra regressao rodando no hmg? Olha a Table 21 nos ultimos N minutos (UTC)
procurando perfis de teste, CompradorConfig de teste e trocas da flag/alcada. Saida: LIVRE ou OCUPADO."""
import sys, re, json, datetime, requests
B = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\maestro-desk-manager\.env.hmg.supervisor"
MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 15
env = dict(l.strip().split("=", 1) for l in open(B, encoding="utf-8") if "=" in l and not l.startswith("#"))
assert env["DESKMANAGER_PREFIXO"] == "iagenticshmg"
tok = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": env["DESKMANAGER_OPERADOR_KEY"]}, json={"PublicKey": env["DESKMANAGER_AMBIENTE_KEY"]}, timeout=60).json()
H = {"Authorization": tok, "Content-Type": "application/json"}
rows = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=120).json().get("root") or []
corte = (datetime.datetime.utcnow() - datetime.timedelta(minutes=MIN)).strftime("%Y-%m-%d %H:%M:%S")
TESTE = re.compile(r"^(PERFIL:.*(reg|regressao|e2e|teste|example\.com|teste\.local)|COMP:REG-TESTE|CFG:aprovacao_gestor|CFG:alcada_compra|SELECAO:RFQ-E2E|APROVSEL:RFQ-E2E)", re.I)
rec = sorted([r for r in rows if str(r.get("Campo29") or "") >= corte], key=lambda r: str(r.get("Campo29")))
hit = [r for r in rec if TESTE.search(str(r.get("Campo26") or ""))]
print("agora UTC", datetime.datetime.utcnow().strftime("%H:%M"), "| linhas nos ultimos %d min: %d | de teste: %d" % (MIN, len(rec), len(hit)))
for r in hit[-8:]:
    print("  ", r.get("Campo29"), "|", str(r.get("Campo26"))[:45], "|", r.get("Campo27"))
print("OCUPADO" if hit else "LIVRE")
