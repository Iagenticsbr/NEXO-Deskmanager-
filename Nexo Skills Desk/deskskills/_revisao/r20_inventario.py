# -*- coding: utf-8 -*-
"""R20 (SO LEITURA): inventario do que compoe o Nexo (Tables, Embeds, Crons, ARs) e das referencias cruzadas dentro dos Maestros."""
import sys, os, json, re, urllib.parse, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, raw_post, HOST_ENV, PREFIXO
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_inv")
os.makedirs(OUT, exist_ok=True)
tok = login()
def lista(ep):
    raw = api_post(tok, ep + "/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
    try: return json.loads(raw)
    except Exception: return {"raw": raw[:300]}
def um(ep, chave):
    raw = raw_post(tok, ep, {"Chave": chave, "OrigemID": "", "App": "Panel"}, host=HOST_ENV)
    try: return json.loads(raw)
    except Exception: return {"raw": raw[:500]}
inv = {}
for ep in ("/TablesCMaestro", "/EmbedMaestro", "/CronMaestro", "/ARMaestro", "/Maestro"):
    inv[ep] = lista(ep)
    r = inv[ep]
    print("==", ep, "total", r.get("total"), "| chaves exemplo:", [ (x.get("Chave"), x.get("Titulo") or x.get("Nome")) for x in (r.get("root") or [])][:60])
json.dump(inv, open(os.path.join(OUT, "listas.json"), "w", encoding="utf-8"), ensure_ascii=False)
# detalhe de 1 table, 1 embed, 1 cron para conhecer o formato
t0 = (inv["/TablesCMaestro"].get("root") or [{}])[0].get("Chave")
d = um("/TablesCMaestro", t0)
print("\n== detalhe table", t0, "chaves:", list(d.keys()) if isinstance(d, dict) else d)
json.dump(d, open(os.path.join(OUT, "table_exemplo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
