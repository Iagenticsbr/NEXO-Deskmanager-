# -*- coding: utf-8 -*-
"""R17 diag (leitura): API de Clientes (colunas/busca), conteudo das Observacoes e reproducao da chamada de IA do Sugerir_Fornecedores."""
import sys, re, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
by = {b["name"]: b for b in f["config"]}
print("PARSE_Config_Sourcing:", by["PARSE_Config_Sourcing"]["jsonata"][:400])
H = {"Authorization": tok, "Content-Type": "application/json"}
t0 = time.time()
r = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on", "Observacoes": "on"}}, timeout=120)
rows = r.json().get("root", [])
print("\nlista com Cnpj+Observacoes: %.1fs, %d linhas, chaves da 1a linha: %s" % (time.time() - t0, len(rows), sorted(rows[0].keys())))
print("   Observacoes presente na lista?", any(str(x.get("Observacoes", "")).strip() for x in rows[:50]), "| Cnpj presente?", any(str(x.get("Cnpj", "")).strip() for x in rows[:50]))
# busca server-side
for q in ("TI e Tecnologia", "Cloud", "Sistemas Prime"):
    t0 = time.time()
    rr = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": q, "Ativo": "S", "Colunas": {"Chave": "on", "Fantasia": "on"}}, timeout=120).json().get("root", [])
    print("Pesquisa=%r -> %d resultado(s) em %.1fs" % (q, len(rr), time.time() - t0))
# observacoes de amostra
print("\n-- amostra de Observacoes (detalhe) --")
for ch in (1029, 1020, 1015, 40, 30, 19):
    try:
        t = requests.post("https://api.desk.ms/Clientes", headers=H, json={"Chave": ch}, timeout=60).json().get("TCliente", {})
        print(ch, "|", t.get("Fantasia"), "| Fornecedor:", t.get("Fornecedor"), "| Obs:", repr(str(t.get("Observacoes", ""))[:260]))
    except Exception as e:
        print(ch, "erro", e)
# distribuicao: quantos tem algo alem de 'Categoria:' nas observacoes (amostra de 80 dos mais antigos e novos)
amostra = [x for x in rows if str(x.get("Fornecedor", "")).upper() == "S"]
import random
random.seed(1)
amostra = random.sample(amostra, 60)
com_desc = 0; so_cat = 0; vazio = 0
for c in amostra:
    t = requests.post("https://api.desk.ms/Clientes", headers=H, json={"Chave": c["Chave"]}, timeout=60).json().get("TCliente", {})
    o = str(t.get("Observacoes", "") or "")
    resto = re.sub(r"Categoria:[^\n\r]*", "", o, flags=re.I).strip()
    if not o.strip(): vazio += 1
    elif len(resto) < 15: so_cat += 1
    else: com_desc += 1
print("\namostra aleatoria de 60 fornecedores: sem observacoes=%d | so 'Categoria:'=%d | com texto descritivo=%d" % (vazio, so_cat, com_desc))
# reproduz a chamada de IA do Sugerir com os 15 primeiros
cands = []
for c in [x for x in rows if str(x.get("Fornecedor", "")).upper() == "S"][:15]:
    t = requests.post("https://api.desk.ms/Clientes", headers=H, json={"Chave": c["Chave"]}, timeout=60).json().get("TCliente", {})
    cands.append({"chave": c["Chave"], "nome": t.get("Fantasia"), "email": t.get("Email"), "observacoes": t.get("Observacoes", "")})
sysm = by["PARSE_Sugerir_Fornecedores"]["jsonata"]
i0 = sysm.index("prompt_system = (")
i1 = sysm.index("prompt_user = ")
g = {}
exec(sysm[i0:i1], g)
user = json.dumps({"item": "Notebook corporativo HP EliteBook i7 32GB", "categoria": "", "quantidade": "10", "valor_estimado": "5000", "fornecedores_homologados_cadastrados": cands}, ensure_ascii=False)
t0 = time.time()
ia = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H, json={"system": g["prompt_system"], "user": user}, timeout=120)
print("\nIA: HTTP %s em %.1fs; corpo: %s" % (ia.status_code, time.time() - t0, ia.text[:700].replace("\n", " ")))
