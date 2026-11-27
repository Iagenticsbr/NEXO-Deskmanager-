import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8451")
by = {b["name"]: b for b in f["config"]}
for n in ("PARSE_Buscar_Fornecedor_Cadastro", "PARSE_Consultar_CNPJ_Cadastro"):
    c = by[n]["jsonata"]
    print("=====", n, len(c))
    print(c[:4200])
d2, f2, _ = dd.pull("8195")
h = {b["name"]: b for b in f2["config"]}["PARSE_Page_Html"]["jsonata"]
for fn in ("sugerirFornecedores", "buscarFornecedorIA", "buscarFornecedorCadastro", "renderSugestoes", "convidarSugeridos", "renderForn"):
    i = h.find("function " + fn)
    j = h.find("async function " + fn)
    k = i if i > -1 else j
    print("\n--- front:", fn, "pos", k)
    if k > -1:
        print(h[k:k + 1500].replace("\\n", "\n"))
