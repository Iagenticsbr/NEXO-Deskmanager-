import json, urllib.request, ssl, datetime, os

CTX = ssl.create_default_context()
with open("_extrator_temp_info.json", "r", encoding="utf-8") as f:
    info = json.load(f)

tok = info["token"]
payload = json.dumps({"tid": 3}).encode()
req = urllib.request.Request(tok, data=payload, headers={"Content-Type": "application/json"}, method="POST")
with urllib.request.urlopen(req, context=CTX, timeout=60) as resp:
    out = resp.read().decode("utf-8", errors="replace")

print("Resposta (len=%d):" % len(out))
d = json.loads(out)
print("ok:", d.get("ok"), "| erro:", d.get("erro"))
dados = json.loads(d.get("dados_json", "{}"))
rows = dados.get("rows", [])
print("Total registros extraidos da Table 3:", len(rows))

bkdir = os.path.join("backups", "IAG-42-MIGRACAO-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "registros_crus_000003.json"), "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)
print("Salvo em:", os.path.join(bkdir, "registros_crus_000003.json"))

for r in rows:
    print("  Chave=%s Campo26(RC)=%s Campo27(RFQ)=%s Campo33(Status)=%s" % (
        r.get("Chave"), r.get("Campo26"), r.get("Campo27"), r.get("Campo33")))
