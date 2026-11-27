# -*- coding: utf-8 -*-
"""R18 teste LOCAL (dados vivos; leitura) dos blocos novos do 8451."""
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
import r18_8451_busca as b

d, f, tok = dd.pull("8451")
cfgsrc = {x["name"]: x for x in f["config"]}
C = {c["key"]: c["value"] for c in f["constants"]}
CFG = {k: v for k, v in {"clientes_url": C.get("CST_CLIENTES_URL"), "usuarios_url": C.get("CST_USUARIOS_URL"), "ai_url": C.get("CST_AI_URL")}.items() if v}
print("constantes do 8451:", sorted(C.keys()))
print("cfg urls efetivas:", sorted(CFG.keys()))


def run(bloco, begin):
    mem = {"BEGIN_init": begin, "PARSE_Authorization": {"Authorization": tok}, "PARSE_Config_Sourcing": CFG}
    g = {"memoria": mem}
    t0 = time.time()
    exec(b.BLOCOS[bloco].split("\n", 1)[1], g)
    return g["response"], time.time() - t0


def show(tag, r, dt, chave):
    try:
        lst = json.loads(r.get(chave) or "[]")
    except Exception:
        lst = []
    print("\n[%s] %.1fs -> %d | aviso: %s | erro: %s" % (tag, dt, len(lst), (r.get("aviso_geral") or "")[:200], r.get("erro", "")))
    for s in lst:
        print("    %-9s chave=%-5s %-34s cat=%-26s fonte=%-5s | %s" % (s.get("tipo"), s.get("chave_cliente") or s.get("chave") or "-", str(s.get("nome"))[:34], str(s.get("categoria") or "")[:26], s.get("fonte") or "", str(s.get("motivo") or "")[:70]))
    return lst


for item, cat in (("Notebook corporativo HP EliteBook i7 32GB", "TI-HARDWARE"), ("Notebook corporativo HP EliteBook i7 32GB", ""), ("Locação de equipamento audiovisual - projetor", "SERV-MKT"), ("Caixas de papelão para expedição", ""), ("Helicóptero para resgate", "")):
    r, dt = run("PARSE_Sugerir_Fornecedores", {"item": item, "categoria": cat, "qtd": "10", "valor": "5000"})
    show("Sugerir | %s | cat=%s" % (item[:36], cat), r, dt, "sugestoes_json")
for termos, item in (("notebooks e informática", "Notebook"), ("eventos e cenografia", ""), ("parafusos e fixação", "Cadeira de escritório")):
    r, dt = run("PARSE_Buscar_Fornecedor_IA", {"termos": termos, "item": item, "qtd": "1", "valor": "1"})
    lst = show("Busca IA | %s | item_rc=%s" % (termos, item), r, dt, "resultados_json")
    for s in lst:
        if s.get("tipo") == "homologado":
            print("       compativel_rc=%s alerta=%s" % (s.get("compativel_rc"), (s.get("alerta") or "")[:80]))
for pl in ({"categoria": "TI e Tecnologia"}, {"nome": "Cloud"}, {"categoria": "LOG-EMBALAGEM", "nome": "Caixas"}, {"descricao": "notebooks"}, {}):
    r, dt = run("PARSE_Buscar_Fornecedor_Cadastro", pl)
    show("Cadastro %s" % pl, r, dt, "resultados_json")
det = requests.post("https://api.desk.ms/Clientes", headers={"Authorization": tok, "Content-Type": "application/json"}, json={"Chave": 1025}, timeout=60).json().get("TCliente", {})
for tag, c in (("CNPJ existente (1025)", det.get("Cnpj")), ("CNPJ inexistente", "00.000.000/0001-91"), ("CNPJ curto", "123")):
    r, dt = run("PARSE_Consultar_CNPJ_Cadastro", {"cnpj": c})
    print("\n[%s] %.1fs -> %s" % (tag, dt, {k: (v if k == "encontrado" else "..") for k, v in r.items()}))
