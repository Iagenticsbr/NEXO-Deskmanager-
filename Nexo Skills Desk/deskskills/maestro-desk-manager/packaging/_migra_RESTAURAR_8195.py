"""RESTAURACAO DE EMERGENCIA: restaura o Fluxo do 8195 a partir do backup
salvo imediatamente antes da ultima gravacao (que zerou o Fluxo).
"""
import json, sys, time
from _dm_conn import login, raw_put, HOST_ENV

BACKUP_PATH = "backups/IAG-42-APONTAR26-8195-20260929T174353/maestro-8195.json"

with open(BACKUP_PATH, "r", encoding="utf-8") as f:
    d = json.load(f)
tm = d["TMaestro"]
print("Restaurando a partir de:", BACKUP_PATH)
print("Fluxo len no backup:", len(tm["Fluxo"]))

t = login()
form = {"Dados": json.dumps({"TMaestro": tm}, ensure_ascii=False), "Menu": "FluxoMConstrutor", "App": "Ticket"}
ultimo = None
for i in range(1, 15):
    try:
        out = raw_put(t, "/Maestro", form, host=HOST_ENV)
        print("PUT resp (tentativa %d):" % i, out[:150])
        ultimo = None
        break
    except Exception as e:
        ultimo = e
        print("tentativa %d falhou: %s" % (i, str(e)[:150]))
        time.sleep(min(4 * i, 20))
if ultimo:
    print("FALHOU:", str(ultimo)[:200])
    sys.exit(1)
