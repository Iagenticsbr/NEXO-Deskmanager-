import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
t = login()
for ch in ["8784", "8704", "8195"]:
    d = json.loads(api_post(t, "/Maestro", {"Chave": ch}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
    tm = d["TMaestro"]
    print(ch, {k: (v if k != "Fluxo" else "...") for k, v in tm.items() if k not in ("Fluxo",) and len(str(v)) < 120})
    tok = tm.get("Token") or tm.get("Tokens")
    print("  token-shape:", type(tok).__name__, (str(tok)[:6] + "***") if tok else None)
