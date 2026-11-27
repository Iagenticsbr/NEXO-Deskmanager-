import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8784")
b = {x["name"]: x for x in f["config"]}
c = b["PARSE_ListarFornecedores"]["jsonata"]
open("live/8784_ListarFornecedores.py.txt", "w", encoding="utf-8").write(c)
open("live/8784_ImportarFornecedores.py.txt", "w", encoding="utf-8").write(b["PARSE_ImportarFornecedores"]["jsonata"])
i = c.index("r = _nx_guard(")
print(c[i:])
print("\n--- arvore (CASE_ListarFornecedores / Importar) ---")
for p in f["tree"].split(";"):
    if "Fornecedores" in p:
        print("  ", p[-110:])
print("\nresponse_model Importar:", b["PARSE_ImportarFornecedores"].get("response_model"))
print("response_model Listar:", b["PARSE_ListarFornecedores"].get("response_model"))
