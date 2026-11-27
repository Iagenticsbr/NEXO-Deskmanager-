# -*- coding: utf-8 -*-
"""R18 teste LOCAL (blocos patchados executados contra a base viva; fornecedores [TESTE REG] criados e APAGADOS no fim)."""
import sys, json, time, hmac, hashlib, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
import r18_8451_busca as b51
import r18_patches as P

d8, f8, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f8["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
ME = MASTERS.split(",")[0].strip()
H = {"Authorization": tok, "Content-Type": "application/json"}
CLI = "https://api.desk.ms/Clientes"
d84, f84, _ = dd.pull("8784")
B84 = {x["name"]: x for x in f84["config"]}
LISTAR = P.patch_listar(B84["PARSE_ListarFornecedores"]["jsonata"])
IMPORTAR = P.patch_importar(B84["PARSE_ImportarFornecedores"]["jsonata"])
ATUAL = P.ATUALIZAR
for n, c in (("listar", LISTAR), ("importar", IMPORTAR), ("atualizar", ATUAL)):
    compile(c.split("\n", 1)[1], n, "exec"); c.encode("cp1252")
print("compilacao OK")


def sign(email=ME, nome="Ronaldo Bueno"):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def run84(code, bt):
    bt = dict(bt); bt["ctx"] = sign()
    g = {"memoria": {"BEGIN_init": bt, "PARSE_Config28": {"nx_secret": SECRET, "nx_masters": MASTERS}, "PARSE_Authorization": {"Authorization": tok}}}
    exec(code.split("\n", 1)[1], g)
    return g["resultado"]


def run51(bloco, begin):
    g = {"memoria": {"BEGIN_init": begin, "PARSE_Authorization": {"Authorization": tok}, "PARSE_Config_Sourcing": {}}}
    exec(b51.BLOCOS[bloco].split("\n", 1)[1], g)
    return g["response"]


criados = []


def novo(nome, email, cnpj, obs):
    r = requests.put(CLI, headers=H, json={"TCliente": {"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": nome, "RazaoSocial": nome, "Email": email, "Cnpj": cnpj, "Observacoes": obs}}, timeout=60)
    ch = "".join(c for c in r.text if c.isdigit())
    criados.append(ch)
    return ch


try:
    print("\n== Importar: descricao obrigatoria ==")
    t1 = novo("[TESTE REG] Legado Sem Descricao", "legado@teste.local", "11.111.111/0001-91", "Categoria: TI e Tecnologia")
    linhas = [
        {"n": 2, "nome": "[TESTE REG] Alfa Informatica", "cnpj": "", "email": "alfa@teste.local", "categoria": "TI e Tecnologia", "descricao": "Revende notebooks, desktops e perifericos de informatica para empresas"},
        {"n": 3, "nome": "[TESTE REG] Sem Descricao", "cnpj": "", "email": "semdesc@teste.local", "categoria": "TI e Tecnologia", "descricao": ""},
        {"n": 4, "nome": "[TESTE REG] Descricao Curta", "cnpj": "", "email": "curta@teste.local", "categoria": "TI e Tecnologia", "descricao": "TI geral"},
        {"n": 5, "nome": "[TESTE REG] Legado Sem Descricao", "cnpj": "", "email": "legado@teste.local", "categoria": "", "descricao": "Presta suporte tecnico e manutencao de computadores"},
        {"n": 6, "nome": "[TESTE REG] Beta Papelaria", "cnpj": "", "email": "beta@teste.local", "categoria": "Administrativo e Escritorio", "descricao": "Vende papelaria, cadeiras e materiais de escritorio"},
        {"n": 7, "nome": "[TESTE REG] Gama Cenografia", "cnpj": "", "email": "gama@teste.local", "categoria": "Marketing e Eventos", "descricao": "Monta cenografia, stands e estruturas para eventos corporativos"}]
    r = run84(IMPORTAR, {"acao": "ImportarFornecedores", "linhas": linhas})
    inv = json.loads(r["invalidos_json"])
    print("ok=%s criados=%s existentes=%s atualizados=%s invalidos=%s" % (r["ok"], r["criados"], r["existentes"], r.get("atualizados"), [(x["linha"], x["motivo"][:40]) for x in inv]))
    assert r["ok"] == "S" and r["criados"] == 3 and r["atualizados"] == 1 and len(inv) == 2, r
    ob = requests.post(CLI, headers=H, json={"Chave": t1}, timeout=60).json()["TCliente"]["Observacoes"]
    print("legado apos importar:", repr(ob))
    assert "Categoria: TI e Tecnologia" in ob and "Descricao: Presta suporte tecnico" in ob
    for n_ in ("Alfa", "Beta", "Gama"):
        rows = requests.post(CLI + "/lista", headers=H, json={"Pesquisa": "[TESTE REG] " + n_, "Ativo": "S", "Colunas": {"Chave": "on"}}, timeout=60).json().get("root", [])
        criados.extend(str(x["Chave"]) for x in rows if str(x["Chave"]) not in criados)
    print("\n== AtualizarDescricaoFornecedor ==")
    rr = run84(ATUAL, {"acao": "AtualizarDescricaoFornecedor", "chave": t1, "descricao": "curta"})
    print("curta ->", rr["ok"], rr["erro"][:60]); assert rr["ok"] == "N"
    rr = run84(ATUAL, {"acao": "AtualizarDescricaoFornecedor", "chave": t1, "descricao": "Presta suporte tecnico, manutencao e venda de notebooks usados"})
    print("valida ->", rr["ok"], rr["descricao"][:50]); assert rr["ok"] == "S"
    ob = requests.post(CLI, headers=H, json={"Chave": t1}, timeout=60).json()["TCliente"]["Observacoes"]
    print("obs final:", repr(ob)); assert ob.count("Descricao:") == 1 and "notebooks usados" in ob and "Categoria: TI e Tecnologia" in ob
    print("\n== Listar devolve descricao ==")
    r = run84(LISTAR, {"acao": "ListarFornecedores"})
    lst = json.loads(r["fornecedores_json"])
    mine = [x for x in lst if x["nome"].startswith("[TESTE REG]") and any(k in x["nome"] for k in ("Alfa Informatica", "Beta Papelaria", "Gama Cenografia", "Legado Sem Descricao"))]
    print("fornecedores:", len(lst), "| de teste com descricao:", [(x["nome"][12:30], bool(x["descricao"])) for x in mine])
    assert all(x["descricao"] for x in mine)
    print("\n== Buscas com fornecedores DESCRITOS (IA + regra) ==")
    for tag, bloco, pl, chave in (("Sugerir Notebook", "PARSE_Sugerir_Fornecedores", {"item": "Notebook corporativo i7 16GB", "categoria": ""}, "sugestoes_json"),
                                  ("Sugerir Cenografia p/ evento", "PARSE_Sugerir_Fornecedores", {"item": "Montagem de stand para feira", "categoria": ""}, "sugestoes_json"),
                                  ("Busca IA 'papelaria'", "PARSE_Buscar_Fornecedor_IA", {"termos": "papelaria e cadeiras de escritorio", "item": "Cadeira de escritorio"}, "resultados_json"),
                                  ("Busca IA 'eventos'", "PARSE_Buscar_Fornecedor_IA", {"termos": "estrutura para eventos", "item": ""}, "resultados_json")):
        t0 = time.time()
        r = run51(bloco, pl)
        lst = json.loads(r[chave] or "[]")
        print("[%s] %.1fs aviso=%s" % (tag, time.time() - t0, (r.get("aviso_geral") or "")[:100]))
        for s in lst:
            print("     %-9s %-38s fonte=%-5s | %s" % (s["tipo"], s["nome"][:38], s.get("fonte"), (s.get("motivo") or "")[:70]))
    r = run51("PARSE_Buscar_Fornecedor_Cadastro", {"descricao": "cenografia"})
    print("[Cadastro por descricao 'cenografia'] ->", [(x["nome"][:30], x["descricao"][:30]) for x in json.loads(r["resultados_json"])])
    r = run51("PARSE_Consultar_CNPJ_Cadastro", {"cnpj": "11.111.111/0001-91"})
    print("[CNPJ do legado] ->", r["encontrado"], "| descricao:", r["descricao"][:40])
finally:
    for ch in criados:
        try:
            requests.delete(CLI, headers=H, json={"Chave": ch}, timeout=60)
        except Exception as e:
            print("falha limpeza", ch, e)
    rows = requests.post(CLI + "/lista", headers=H, json={"Pesquisa": "[TESTE REG]", "Ativo": "S", "Colunas": {"Chave": "on", "Fantasia": "on"}}, timeout=60).json().get("root", [])
    print("\nresiduo [TESTE REG] em Clientes:", len([x for x in rows if "[TESTE REG]" in str(x.get("Fantasia"))]))
