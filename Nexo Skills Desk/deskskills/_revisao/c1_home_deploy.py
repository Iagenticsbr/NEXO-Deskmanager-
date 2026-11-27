"""Deploy IAG-47 backend (HomePerfil + MiaComando) no 8784. Dry-run por padrao; --apply para gravar.
Patch cirurgico: so adiciona/atualiza os blocos CASE_/PARSE_ das 2 acoes novas; backup antes do PUT."""
import sys, json
import dm_deploy as dd
import c1_home_backend as be

APPLY = "--apply" in sys.argv
CHAVE = "8784"

d, fluxo, tok = dd.pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
antes_nomes = set(b["name"] for b in fluxo["config"])

be.add_cases(fluxo)

novos = [b["name"] for b in fluxo["config"] if b["name"] not in antes_nomes]
# blocos que mudaram (atualizacao de PARSE existente)
mud = []
orig_by = {b["name"]: b for b in orig["config"]}
for b in fluxo["config"]:
    o = orig_by.get(b["name"])
    if o is not None and b != o:
        mud.append(b["name"])
esperado = {"CASE_HomePerfil", "PARSE_HomePerfil", "CASE_MiaComando", "PARSE_MiaComando"}
difs = set(novos) | set(mud)
print("novos:", sorted(novos))
print("alterados:", sorted(mud))
assert difs <= esperado, "mudou algo inesperado: %s" % (difs - esperado)

# node-less check: python compile ja feito no __main__ do backend; validar tree
for a in ("HomePerfil", "MiaComando"):
    assert ("CASE_" + a) in fluxo["tree"] and ("PARSE_" + a) in fluxo["tree"], a

if not APPLY:
    print("DRY-RUN ok (use --apply)")
    sys.exit(0)

bk = dd.backup(CHAVE, d, "IAG-47-8784-HOME")
n = dd.put(CHAVE, fluxo, tok)
d2, f2, _ = dd.pull(CHAVE, tok)
f2n = {b["name"]: b for b in f2["config"]}
for a in ("HomePerfil", "MiaComando"):
    assert ("PARSE_" + a) in f2n, "PARSE_%s ausente pos-PUT" % a
    assert f2n["PARSE_" + a]["jsonata"] == {"HomePerfil": be.HOME, "MiaComando": be.COMANDO}[a], "corpo divergente pos-PUT: %s" % a
    assert ("CASE_" + a) in f2["tree"]
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
