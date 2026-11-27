"""Sonda segura no 8162: Aprovar com chave INEXISTENTE (retorna 'RC nao encontrada' antes de qualquer escrita). Mostra so as chaves da resposta."""
import sys, re, json, base64, ssl, urllib.request
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
URL = FR["alc"].replace("&get=true", "")
for acao, pl in (("Aprovar", {"chave": "RC-INEXISTENTE-AUDITORIA-13", "aprovador": "auditoria"}), ("Reprovar", {"chave": "RC-INEXISTENTE-AUDITORIA-13", "aprovador": "auditoria", "motivo": "x"})):
    p = dict(pl); p["acao"] = acao
    r = urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST"), context=ssl.create_default_context(), timeout=90).read().decode()
    j = json.loads(r)
    print(acao, "->", {k: (len(str(v)) if v not in ("", None) else "vazio") for k, v in j.items()} if isinstance(j, dict) else type(j))
    print("   erro =", j.get("erro") if isinstance(j, dict) else "")
