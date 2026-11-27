# -*- coding: utf-8 -*-
"""R36 (SO LEITURA na origem): valida se o Migrador consegue levar SO o Nexo Compras para outro ambiente.
Roda o backend real do Migrador localmente (como o r20_teste_local) e confere, para os 15 Maestros do Nexo:
- dependencias (Tables, Maestros chamados, crons, embeds) e se alguma aponta para fora do Nexo;
- simulacao da transformacao com mapa ficticio: residuos da origem = 0.
Saida: r36_out.json + resumo no console."""
import os, sys, json, time, secrets, urllib.parse
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import _dm_conn
AQUI = os.path.dirname(os.path.abspath(__file__))
import hmac as _hm, hashlib as _hl
SEG = "s" * 64
CODE = (open(os.path.join(AQUI, "r20_migrador_backend.py"), encoding="utf-8").read().replace("__SELF_CHAVE__", "8923")
        .replace("__PREFIXO_ORIGEM__", _dm_conn.PREFIXO).replace("__SEGREDO__", SEG).replace("__OPERADORES__", "4").replace("__MGR_TID__", "43"))
_m = "4|%d" % (int(time.time()) + 43200); TICKET = _m + "|" + _hm.new(SEG.encode(), _m.encode(), _hl.sha256).hexdigest()
TOK = _dm_conn.login()

NEXO = ["8162", "8195", "8197", "8238", "8276", "8286", "8451", "8474", "8495", "8557", "8653", "8657", "8684", "8704", "8784"]


def run(payload):
    payload = dict(payload, ticket=TICKET)
    g = {"memoria": {"BEGIN_init": payload, "PARSE_Authorization": {"Authorization": TOK}}}
    exec(compile(CODE, "backend", "exec"), g)
    return g["resultado"]


r = run({"acao": "origem"})
assert r.get("ok") == "S", r
print("origem:", r)
O = {}
INV = run({"acao": "inventario", "origem": O}); assert INV.get("ok") == "S", INV
inv_m = {m["chave"]: m["nome"] for m in INV["maestros"]}
tabs = {t["numero"]: t["titulo"] for t in INV["tables"]}
faltam_inv = [k for k in NEXO if k not in inv_m]
print("inventario do Migrador: %d Maestros, %d Tables, %d Embeds, %d Crons" % (len(inv_m), len(tabs), len(INV["embeds"]), len(INV["crons"])))
print("Nexo fora do inventario:", faltam_inv or "nenhum")

ANAL, tok_or = {}, {}
for k in NEXO:
    a = run({"acao": "analisar", "origem": O, "chave": k}); assert a.get("ok") == "S", (k, a)
    ANAL[k] = a
    tok_or[k] = urllib.parse.parse_qs(urllib.parse.urlparse(a["tokens"]["token"]).query)["token"][0]
# tokens de TODOS os Maestros do inventario, para detectar chamadas a Maestros fora do Nexo
for k in inv_m:
    if k not in tok_or:
        a = run({"acao": "analisar", "origem": O, "chave": k})
        if a.get("ok") == "S":
            tok_or[k] = urllib.parse.parse_qs(urllib.parse.urlparse(a["tokens"]["token"]).query)["token"][0]
for k in NEXO:
    ANAL[k] = run({"acao": "analisar", "origem": O, "chave": k, "tokens_origem": tok_or})

usadas, fora = set(), []
for k, a in ANAL.items():
    usadas |= {int(t) for t in a["tables"]}
    for ref in a["maestros_ref"]:
        if str(ref) not in NEXO:
            fora.append((k, a["nome"], "chama Maestro", ref, inv_m.get(str(ref), "?")))
    print("%s %-44s tables=%s chama=%s crons=%s" % (k, a["nome"][:44], a["tables"], a["maestros_ref"], a["crons"]))
for n in sorted(usadas):
    if n not in tabs:
        fora.append(("-", "-", "Table usada mas fora do inventario", n, ""))
    elif not str(tabs[n]).startswith("Nexo_"):
        fora.append(("-", "-", "Table usada nao e Nexo_", n, tabs[n]))
emb_nexo = [e for e in INV["embeds"] if e["maestro"] in NEXO]
emb_fora = [e for e in INV["embeds"] if e["maestro"] not in NEXO]
cron_nexo = [c for c in INV["crons"] if c.get("maestro_alvo") in NEXO or c.get("requisicao") == "autenticacao" and "comprai" in c["nome"]]

mapa = {"tables": dict((n, n + 100) for n in tabs), "maestros": {}}
for k, a in ANAL.items():
    fake = "destinox.%s.%s" % (int(k) + 50000, secrets.token_hex(20))
    mapa["maestros"][k] = {"chave_destino": str(int(k) + 50000), "origem": a["tokens"],
                           "destino": {"token": "https://hook.exemplo/?token=" + fake, "token_get": "https://hook.exemplo/?token=" + fake + "&get=true",
                                       "token_email": "destinox.%s.Em%s@desk.ms" % (int(k) + 50000, secrets.token_hex(6)),
                                       "token_email_furl": "destinox.%s.Fu%s.furl@desk.ms" % (int(k) + 50000, secrets.token_hex(6))}}
seg = {"CST_NX_SECRET": "nxk_" + secrets.token_hex(24), "CST_SESSION_SECRET": secrets.token_hex(32), "CST_PORTAL_SECRET": secrets.token_hex(24)}
sim = {}
for k in NEXO:
    s = run({"acao": "simular", "origem": O, "chave": k, "prefixo_destino": "destinox", "mapa": mapa, "segredos": seg})
    sim[k] = {"ok": s.get("ok"), "erro": s.get("erro"), "residuos": s.get("residuos"), "est": s.get("estatisticas")}
    print("simular %s ok=%s residuos=%s" % (k, s.get("ok"), s.get("residuos")))

print("\nTables usadas pelo Nexo (%d): %s" % (len(usadas), sorted(usadas)))
print("Embeds do Nexo:", [(e["chave"], e["titulo"], e["maestro"]) for e in emb_nexo])
print("Embeds de fora:", [(e["chave"], e["titulo"], e["maestro"]) for e in emb_fora])
print("Crons:", [(c["chave"], c["nome"], c.get("requisicao"), c.get("maestro_alvo")) for c in INV["crons"]])
print("DEPENDENCIAS FORA DO NEXO:", fora or "nenhuma")
json.dump({"inventario": {"maestros": inv_m, "tables": tabs, "embeds": INV["embeds"], "crons": INV["crons"]},
           "analise": {k: {kk: vv for kk, vv in a.items() if kk != "tokens"} for k, a in ANAL.items()},
           "usadas": sorted(usadas), "fora": fora, "simulacao": sim},
          open(os.path.join(AQUI, "r36_out.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

