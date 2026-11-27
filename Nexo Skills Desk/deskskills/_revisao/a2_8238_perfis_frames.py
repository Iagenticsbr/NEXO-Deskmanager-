import sys, json, base64, time, ast
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

APPLY = "--apply" in sys.argv

OLD_PERFIS = 'perfis.update([p for p in (dd.get("perfis") or []) if p in ("master", "comprador", "gestor")])'
NEW_PERFIS = 'perfis.update([p for p in (dd.get("perfis") or []) if p in ("master", "comprador", "gestor", "superaprovador")])'
OLD_EXIGE = 'exige = {"alc": "comprador", "rfq": "comprador", "spend": "comprador", "apr": "gestor", "adm": "master", "cfg": "master", "torre": "master", "mia": "solicitante"}'
NEW_EXIGE = 'exige = {"alc": "comprador", "rfq": "comprador", "spend": "comprador", "apr": "gestor", "adm": "master", "cfg": "master", "torre": "master", "mia": "solicitante", "ausencia": "gestor", "destravar": "superaprovador"}'

def patch_block(mj):
    assert OLD_PERFIS in mj and OLD_EXIGE in mj
    mj = mj.replace(OLD_PERFIS, NEW_PERFIS, 1)
    mj = mj.replace(OLD_EXIGE, NEW_EXIGE, 1)
    return mj

def patch_frames(fluxo):
    keys = {c["key"]: c for c in fluxo["constants"]}
    fr = json.loads(base64.b64decode(keys["CST_NX_FRAMES_B64"]["value"]).decode())
    adm = fr["adm"]
    changed = False
    for k in ("ausencia", "destravar"):
        if k not in fr:
            fr[k] = adm
            changed = True
    keys["CST_NX_FRAMES_B64"]["value"] = base64.b64encode(json.dumps(fr, ensure_ascii=False, separators=(",", ":")).encode()).decode()
    return changed

def done(fluxo):
    mb = next(b for b in fluxo["config"] if b["name"] == "PARSE_MiniApp")["jsonata"]
    keys = {c["key"]: c for c in fluxo["constants"]}
    fr = json.loads(base64.b64decode(keys["CST_NX_FRAMES_B64"]["value"]).decode())
    return (NEW_EXIGE in mb) and ("superaprovador" in mb) and ("ausencia" in fr) and ("destravar" in fr)

d, fluxo, tok = dd.pull("8238")
mb = next(b for b in fluxo["config"] if b["name"] == "PARSE_MiniApp")
newmb = patch_block(mb["jsonata"])
ast.parse("def _f(memoria):\n" + "\n".join(" " + l for l in newmb.split("\n")[1:]) if newmb.startswith("#python") else newmb) if False else None
mb["jsonata"] = newmb
patch_frames(fluxo)
# validate PARSE_MiniApp still parses (strip trailer: it's #python,response!)
try:
    body = newmb.split("\n", 1)[1]
    ast.parse(body)
    print("PARSE_MiniApp ast.parse OK")
except SyntaxError as e:
    print("WARN ast:", e)

if not APPLY:
    print("DRY RUN: exige/perfis/frames patched in-memory"); sys.exit(0)

for c in range(1, 13):
    d, fluxo, tok = dd.pull("8238")
    if done(fluxo):
        print("8238 persisted (cycle %d)" % c); break
    mb = next(b for b in fluxo["config"] if b["name"] == "PARSE_MiniApp")
    mb["jsonata"] = patch_block(mb["jsonata"])
    patch_frames(fluxo)
    dd.put("8238", fluxo, tok)
    time.sleep(5)
else:
    print("FALHOU"); sys.exit(1)
