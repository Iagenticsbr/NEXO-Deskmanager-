"""IAG-33 backend (8238 PARSE_App): expiracao de rascunhos apos prazo configuravel
(padrao 15 dias). listar_rascunhos passa a ocultar e apagar (best-effort) rascunhos
antigos (Campo30/atualizacao). Uso: python iag33_deploy_backend.py [--apply]"""
import sys, json
from dm_deploy import pull, backup, put

APPLY = "--apply" in sys.argv
CHAVE = "8238"
BLOCO = "PARSE_App"

OLD = '''        rows = data.get("root", []) if isinstance(data, dict) else []
        out = [{"chave": str(r.get("Chave", "")), "label": r.get("Campo27", ""), "atualizado_em": r.get("Campo30", "")} for r in rows if str(r.get("Campo26", "")) == uid]
        return {"ok": True, "rascunhos": out}'''
NEW = '''        rows = data.get("root", []) if isinstance(data, dict) else []
        try:
            prazo_dias = int(cfgv("rascunho_dias", "15") or "15")
        except Exception:
            prazo_dias = 15
        limite = date.today()
        out = []
        for r in rows:
            if str(r.get("Campo26", "")) != uid:
                continue
            quando = str(r.get("Campo30", "") or r.get("Campo29", ""))[:10]
            try:
                dq = datetime.strptime(quando, "%Y-%m-%d").date()
                expirado = (limite - dq).days > prazo_dias
            except Exception:
                expirado = False
            if expirado:
                try:
                    api_request("DELETE", "https://api.desk.ms/TablesMaestro%d" % RASCUNHO_TID, {"Chave": str(r.get("Chave", ""))})
                except Exception:
                    pass
                continue
            out.append({"chave": str(r.get("Chave", "")), "label": r.get("Campo27", ""), "atualizado_em": r.get("Campo30", "")})
        return {"ok": True, "rascunhos": out, "prazo_dias": prazo_dias}'''

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
code = by[BLOCO]["jsonata"]
assert "prazo_dias = int(cfgv" not in code, "ja aplicado?"
assert code.count(OLD) == 1, "ancora listar_rascunhos nao unica"
code = code.replace(OLD, NEW, 1)
compile(code.split("\n", 1)[1], BLOCO, "exec")
print("compile OK | %s %d -> %d bytes" % (BLOCO, len(by[BLOCO]["jsonata"]), len(code)))
by[BLOCO]["jsonata"] = code
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == [BLOCO], difs
if not APPLY:
    print("DRY-RUN")
    sys.exit(0)
bk = backup(CHAVE, d, "IAG-33-8238-EXP")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
assert "prazo_dias = int(cfgv" in {b["name"]: b for b in f2["config"]}[BLOCO]["jsonata"]
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
