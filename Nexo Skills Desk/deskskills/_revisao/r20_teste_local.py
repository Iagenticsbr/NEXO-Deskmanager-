# -*- coding: utf-8 -*-
"""R20: executa o backend do migrador LOCALMENTE (mesmo codigo que vai para o Maestro), so com acoes de LEITURA na origem.
Testa: autoteste, conectar origem, inventario, analisar (16 Maestros), simular (transformacao completa com mapa ficticio)."""
import os, sys, json, time, secrets
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import _dm_conn
CODE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_migrador_backend.py"), encoding="utf-8").read().replace("__SELF_CHAVE__", "0")

def run(payload):
    g = {"memoria": {"BEGIN_init": payload}}
    t = time.time()
    exec(compile(CODE, "backend", "exec"), g)
    return g["resultado"], round(time.time() - t, 1)

r, s = run({"acao": "autoteste"}); print("autoteste", s, "s:", json.dumps(r, ensure_ascii=False)[:700])
r, s = run({"acao": "conectar", "lado": "origem", "prefixo": _dm_conn.PREFIXO, "chave_operador": _dm_conn._OPERADOR, "chave_ambiente": _dm_conn._AMBIENTE})
assert r.get("ok") == "S", r
O = {"prefixo": r["prefixo"], "token": r["token"]}
print("conectar origem", s, "s: prefixo_confirmado=", r["prefixo_confirmado"], "maestros", r["maestros"], "tables", r["tables"])
# negativa: tentar usar a origem como destino
r2, _ = run({"acao": "conectar", "lado": "destino", "prefixo": _dm_conn.PREFIXO, "chave_operador": _dm_conn._OPERADOR, "chave_ambiente": _dm_conn._AMBIENTE, "origem": O})
print("negativa destino=origem:", r2.get("ok"), r2.get("erro"))
r3, _ = run({"acao": "conectar", "lado": "destino", "prefixo": "outroprefixo", "chave_operador": _dm_conn._OPERADOR, "chave_ambiente": _dm_conn._AMBIENTE, "origem": O})
print("negativa prefixo falso:", r3.get("ok"), r3.get("erro"))
# negativa: escrita na origem bloqueada (tenta criar table com origem fingindo de destino via prefixo identico)
r4, _ = run({"acao": "criar_table", "chave": "1", "origem": O, "destino": O})
print("negativa criar_table origem=destino:", r4.get("ok"), r4.get("erro"))

r, s = run({"acao": "inventario", "origem": O}); assert r.get("ok") == "S", r
print("inventario", s, "s: maestros", len(r["maestros"]), "tables", len(r["tables"]), "embeds", len(r["embeds"]), "crons", [(c["nome"], c["requisicao"], c["maestro_alvo"]) for c in r["crons"]])
INV = r
tok_or = {}
ANAL = {}
for m in INV["maestros"]:
    a, s = run({"acao": "analisar", "origem": O, "chave": m["chave"]})
    assert a.get("ok") == "S", a
    ANAL[m["chave"]] = a
    tok_or[m["chave"]] = __import__("urllib.parse").parse.parse_qs(__import__("urllib.parse").parse.urlparse(a["tokens"]["token"]).query)["token"][0]
for k, a in ANAL.items():
    a2, s = run({"acao": "analisar", "origem": O, "chave": k, "tokens_origem": tok_or})
    ANAL[k] = a2
    print("analisar %s %-42s %4.1fs tables=%s refs=%s crons=%s consts=%s" % (k, a2["nome"][:42], s, a2["tables"], a2["maestros_ref"], a2["crons"], [(c["key"], c["tipo"]) for c in a2["constantes"] if c["tipo"] != "normal"]))
# mapa ficticio: tables deslocadas (+100) para exercitar o remapeamento; webhooks ficticios
mapa = {"tables": dict((t["numero"], t["numero"] + 100) for t in INV["tables"]), "maestros": {}}
for k, a in ANAL.items():
    fake = "destinox.%s.%s" % (int(k) + 50000, secrets.token_hex(20))
    mapa["maestros"][k] = {"chave_destino": str(int(k) + 50000), "origem": a["tokens"],
                           "destino": {"token": "https://hook.exemplo/?token=" + fake, "token_get": "https://hook.exemplo/?token=" + fake + "&get=true",
                                       "token_email": "destinox.%s.Em%s@desk.ms" % (int(k) + 50000, secrets.token_hex(6)), "token_email_furl": "destinox.%s.Fu%s.furl@desk.ms" % (int(k) + 50000, secrets.token_hex(6))}}
seg = {"CST_NX_SECRET": "nxk_" + secrets.token_hex(24), "CST_SESSION_SECRET": secrets.token_hex(32), "CST_PORTAL_SECRET": secrets.token_hex(24)}
tot = {}
for k in ANAL:
    r, s = run({"acao": "simular", "origem": O, "chave": k, "prefixo_destino": "destinox", "mapa": mapa, "segredos": seg})
    if r.get("ok") != "S":
        print("SIMULAR FALHOU", k, r); continue
    print("simular %s %4.1fs est=%s residuos=%s tam %d->%d" % (k, s, r["estatisticas"], r["residuos"], r["tamanho_original"], r["tamanho_novo"]))
    for x, v in r["estatisticas"].items():
        tot[x] = tot.get(x, 0) + v
print("TOTAL substituicoes:", tot)
json.dump({"inventario": INV, "analise": {k: {kk: vv for kk, vv in a.items() if kk != "tokens"} for k, a in ANAL.items()}}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_inv", "teste_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
