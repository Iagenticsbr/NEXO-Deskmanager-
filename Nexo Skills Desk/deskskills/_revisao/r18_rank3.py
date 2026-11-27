# -*- coding: utf-8 -*-
"""R18: captura o prompt exato do _ia_rank e testa variantes sobre ele (cria fornecedores [TESTE REG] descritos e apaga)."""
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
import r18_8451_busca as b51
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
CLI = "https://api.desk.ms/Clientes"
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
criados = []
try:
    for nome, email, obs in (("[TESTE REG] Alfa Informatica", "alfa@teste.local", "Categoria: TI e Tecnologia\nDescricao: Revende notebooks, desktops e perifericos de informatica para empresas"),):
        r = requests.put(CLI, headers=H, json={"TCliente": {"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": nome, "RazaoSocial": nome, "Email": email, "Observacoes": obs}}, timeout=60)
        criados.append("".join(c for c in r.text if c.isdigit()))
    code = b51.BLOCOS["PARSE_Sugerir_Fornecedores"].replace("j = _ia(s1, u)", "memoria['_dbg'] = (s1, u); j = _ia(s1, u)", 1)
    mem = {"BEGIN_init": {"item": "Notebook corporativo i7 16GB", "categoria": ""}, "PARSE_Authorization": {"Authorization": tok}, "PARSE_Config_Sourcing": {}}
    g = {"memoria": mem}
    exec(code.split("\n", 1)[1], g)
    s1, u = mem["_dbg"]
    print("PROMPT do rank (user):\n" + u + "\n")

    def go(tag, s, uu, k=3):
        res = []
        for _ in range(k):
            r = requests.post(URL, headers=H, json={"system": s, "user": uu}, timeout=90)
            res.append(r.text[:70].replace("\n", " ") if '"response"' in r.text else "NULL"); time.sleep(0.3)
        print("%-46s %s" % (tag, " || ".join(res)))
    go("original", s1, u)
    linhas = u.split("\n")
    so_desc = "\n".join([linhas[0], linhas[1]] + [l for l in linhas[2:] if not l.rstrip().endswith("| -")])
    go("so os descritos (remove linhas '| -')", s1, so_desc)
    sem_trac = u.replace("| -", "| (nao informado)")
    go("placeholder '(nao informado)'", s1, sem_trac)
    go("sem coluna descricao vazia (nome+cat)", s1, "\n".join(l.rsplit(" | ", 1)[0] if l.rstrip().endswith("| -") else l for l in linhas))
    S3 = 'Dos fornecedores da lista, quais vendem o que a CONSULTA pede? Responda SOMENTE JSON valido em uma linha: {"ids":[numeros]}'
    go("S3 simples no original", S3, u)
    go("lista invertida (descritos primeiro)", s1, "\n".join(linhas[:2] + sorted(linhas[2:], key=lambda l: l.rstrip().endswith("| -"))))
finally:
    for ch in criados:
        requests.delete(CLI, headers=H, json={"Chave": ch}, timeout=60)
    print("limpo:", criados)
