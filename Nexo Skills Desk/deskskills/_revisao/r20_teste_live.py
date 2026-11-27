# -*- coding: utf-8 -*-
"""R20: teste AO VIVO do migrador publicado (8923). So acoes de leitura + negativas de seguranca."""
import os, sys, json, time, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import _dm_conn
import dm_deploy as dd
st = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_inv", "migrador_deploy.json")))
d, f, _ = dd.pull(st["chave"])
URL = d["TMaestro"]["Token"]; GET = d["TMaestro"]["TokenGet"]
def call(p):
    t = time.time(); r = requests.post(URL, json=p, timeout=300)
    try: j = r.json()
    except Exception: j = {"raw": r.text[:200]}
    return j, round(time.time() - t, 1), r.status_code
pg = requests.get(GET, timeout=60)
print("GET pagina:", pg.status_code, len(pg.text), "tem titulo:", "Migrador de Ambiente" in pg.text, "| URL injetada:", URL in pg.text)
r, s, c = call({"acao": "autoteste"}); print("autoteste", c, s, "s", {k: r.get(k) for k in ("ok", "lzss_ok", "est")})
r, s, c = call({"acao": "xyz"}); print("acao invalida:", r)
r, s, c = call({"acao": "conectar", "lado": "origem", "prefixo": _dm_conn.PREFIXO, "chave_operador": "errada", "chave_ambiente": "errada"}); print("chave errada:", r.get("ok"), r.get("erro"))
r, s, c = call({"acao": "conectar", "lado": "origem", "prefixo": _dm_conn.PREFIXO, "chave_operador": _dm_conn._OPERADOR, "chave_ambiente": _dm_conn._AMBIENTE})
print("conectar origem", c, s, "s", r.get("ok"), r.get("prefixo_confirmado"), r.get("maestros"), r.get("tables"), r.get("erro"))
O = {"prefixo": r["prefixo"], "token": r["token"]}
r2, s, c = call({"acao": "conectar", "lado": "destino", "prefixo": _dm_conn.PREFIXO, "chave_operador": _dm_conn._OPERADOR, "chave_ambiente": _dm_conn._AMBIENTE, "origem": O})
print("destino = origem (deve bloquear):", r2.get("ok"), r2.get("erro"))
for ac in ("criar_table", "criar_maestro", "publicar", "criar_cron", "criar_embed"):
    r3, s, c = call({"acao": ac, "chave": "1", "origem": O, "destino": O})
    print("escrita com destino=origem [%s]:" % ac, r3.get("ok"), r3.get("erro"))
r3, s, c = call({"acao": "criar_table", "chave": "1", "origem": O, "destino": {"prefixo": "outro", "token": O["token"]}})
print("destino com token da origem e prefixo falso:", r3.get("ok"), r3.get("erro"))
r, s, c = call({"acao": "inventario", "origem": O})
print("inventario", c, s, "s", r.get("ok"), len(r.get("maestros") or []), "maestros", len(r.get("tables") or []), "tables", len(r.get("embeds") or []), "embeds", len(r.get("crons") or []), "crons", r.get("erro", ""))
print("  migrador fora do inventario:", all(m["chave"] != st["chave"] for m in r.get("maestros") or []), "| embed do migrador fora:", all(e["maestro"] != st["chave"] for e in r.get("embeds") or []))
INV = r
toks, AN = {}, {}
for m in INV["maestros"]:
    a, s, c = call({"acao": "analisar", "origem": O, "chave": m["chave"]})
    AN[m["chave"]] = a
    toks[m["chave"]] = a["tokens"]["token"].split("token=")[1].split("&")[0]
mapa = {"tables": {}, "maestros": {}}
for k, a in AN.items():
    fk = "simulado.%s.%s" % (k, "x" * 40)
    mapa["maestros"][k] = {"chave_destino": "0", "origem": a["tokens"], "destino": {"token": "https://simulado/?token=" + fk, "token_get": "", "token_email": "simulado.%s.e@desk.ms" % k, "token_email_furl": "simulado.%s.f.furl@desk.ms" % k}}
mx = 0
for k in ("8784", "8238", "8495"):
    r, s, c = call({"acao": "simular", "origem": O, "chave": k, "prefixo_destino": "simulado", "mapa": mapa, "segredos": {"CST_NX_SECRET": "nxk_novo"}})
    mx = max(mx, s)
    print("simular", k, c, s, "s", r.get("ok"), r.get("estatisticas"), "residuos:", r.get("residuos"), r.get("erro", ""))
print("maior tempo de simulacao: %.1fs" % mx)
