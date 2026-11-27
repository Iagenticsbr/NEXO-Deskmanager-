import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8451")
by = {b["name"]: b for b in f["config"]}
for n in ("HTTP_Enviar_Convite_RFQ", "HTTP_Enviar_Copia_Rastreio"):
    b = by[n]
    print("=====", n, "| chaves:", sorted(b.keys()))
    print(json.dumps({k: (v if k not in ("body",) else str(v)[:300]) for k, v in b.items() if k != "name"}, ensure_ascii=False)[:1200])
