import re, sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8195")
b = {x["name"]: x for x in f["config"]}
for n in ("PARSE_Listar", "PARSE_Dossie"):
    code = b[n]["jsonata"]
    i = code.index("masters = [")
    print("=====", n, len(code))
    print(code[max(0, i - 1500):i + 2200])
