"""Sonda somente-leitura: mostra campos nao vazios de 1-2 linhas por tabela (valores truncados)."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
tok = login()
H = {"Authorization": tok, "Content-Type": "application/json"}
for n in (1, 26, 6, 7, 11):
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=60)
    rows = (r.json() or {}).get("root") or []
    print("== Table %d: %d linhas" % (n, len(rows)))
    for row in rows[-2:]:
        print({k: str(v)[:60] for k, v in row.items() if v not in ("", None) and k.startswith(("Campo", "Chave"))})
