# -*- coding: utf-8 -*-
"""R25: teste do caminho FELIZ do convite no hmg (o IF_Convite_OK deixa passar e o SMTP continua sendo chamado).
Usa um solicitante/cliente JA EXISTENTE do hmg (nao cria Cliente nem Usuario) e uma RFQ ficticia; o convite vai para o
e-mail desse solicitante. Depois apaga as linhas criadas nas Tables 6 (convite) e 10 (timeline).
Uso: python r25_teste_convite_ok.py <email_existente> [amb]"""
import sys, os, re, json, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb(sys.argv[2] if len(sys.argv) > 2 else "hmg"); A.login()
email = sys.argv[1].strip().lower()
HJ = {"Authorization": A.tok, "Content-Type": "application/json"}
us = requests.post("https://api.desk.ms/Usuarios/lista", headers=HJ, json={"Pesquisa": email, "Ativo": "S", "Colunas": {"Chave": "on", "CodigoCliente": "on", "Email": "on"}, "Ordem": []}).json().get("root") or []
u = [x for x in us if str(x.get("Email", "")).strip().lower() == email]
assert u and u[0].get("CodigoCliente"), "solicitante nao encontrado no hmg"
chave = [m["Chave"] for m in A.lista("/Maestro") if m.get("Nome") == "RFQ - Sourcing de Fornecedores (IA)"][0]
d, f = A.pull(chave); url = d["TMaestro"]["Token"]
sfx = hex(int(time.time()))[2:].upper()[:6]; rfq = "RFQ-TESTER25-" + sfx
corpo = {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": str(u[0]["CodigoCliente"]), "nome": "[TESTE R25] Convite",
         "email": email, "motivo": "teste R25", "chaveRFQ": rfq, "chaveRC": "RC-TESTER25", "item": "Teste R25 (ignorar)", "qtd": "1"}
r = requests.post(url, json=corpo, timeout=170)
print("HTTP", r.status_code, r.text[:200])
time.sleep(4)
H = {"Authorization": A.tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}
lg = requests.post(A.host + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % chave, headers=H).json()
desc = (lg["root"][0].get("Descricao") or "").replace("\\/", "/")
txt = re.sub(r"\s+", " ", requests.get([l for l in re.findall(r'href="([^"]+)"', desc) if "log.info" in l][0], timeout=20).text)
print("log:", txt[txt.find("PARSE_Provisionar"):][:700])
passou = "IF_Convite_OK 200-TRUE" in txt and "TRUE_Convite_OK" in txt and "HTTP_Enviar_Convite_RFQ Iniciando" in txt
# limpeza
apagados = []
for n, col in ((6, "Campo26"), (10, "Campo26")):
    rows = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers=HJ, json={"Pesquisa": rfq, "Ativo": "1"}).json().get("root") or []
    for x in rows:
        if str(x.get(col)) == rfq:
            rr = requests.delete("https://api.desk.ms/TablesMaestro%d" % n, headers=HJ, json={"Chave": str(x["Chave"])})
            apagados.append((n, x["Chave"], rr.status_code))
print("limpeza:", apagados)
print("RESULTADO:", "OK (IF deixou passar e o SMTP foi chamado)" if passou else "FALHOU")
sys.exit(0 if passou else 1)
