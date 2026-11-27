# -*- coding: utf-8 -*-
"""R22 (SO LEITURA): de onde pode vir 'token not found' - respostas da Desk para tokens/chaves invalidos."""
import requests
H = lambda t: {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}
for tok in ("abc", "", "Esta faltando a chave do Ambiente"):
    r = requests.post("https://iagentics.desk.ms/Maestro/lista", headers=H(tok), data={"Dados": '{"Pesquisa":"","Ativo":"1","Ordem":[]}', "App": "Panel"}, timeout=30)
    print("lista tok=%r" % tok[:10], r.status_code, r.text[:160])
for op, amb in (("x" * 40, ""), ("", "y" * 40), ("x" * 40, "y" * 40)):
    r = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": op, "Content-Type": "application/json"}, json={"PublicKey": amb}, timeout=30)
    print("login op=%d amb=%d" % (len(op), len(amb)), r.status_code, r.text[:150])
