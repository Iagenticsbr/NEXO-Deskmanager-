import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
t = login()
d = json.loads(api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
print(list(d.keys()))
tm = d["TMaestro"]
print(list(tm.keys()))
for k, v in tm.items():
    if k != "Fluxo" and len(str(v)) > 120:
        s = str(v)
        print(k, type(v).__name__, len(s))
        if "onst" in k:
            try:
                arr = json.loads(s) if isinstance(v, str) else v
                print([ (c.get("Nome") or c.get("nome") or list(c.keys())) for c in arr][:40] if isinstance(arr, list) else list(arr.keys())[:40])
            except Exception as e:
                print("err", e, s[:200])
