import json
f = json.load(open("live/8238.json", encoding="utf-8"))
for c in f["constants"]:
    if c["key"] in ("CST_API_BASE", "CST_SESSION_TTL", "CST_ENVIA_EMAIL", "CST_PREFIXO_AMBIENTE", "CST_STATUS_ABERTO"):
        print(c["key"], repr(c["value"])[:80], {k: v for k, v in c.items() if k not in ("key", "value")})
    if c["key"] == "CST_SESSION_SECRET":
        print("SECRET len", len(c["value"]), "starts with quote:", c["value"][:1] == '"')
pm = next(b for b in f["config"] if b["name"] == "PARSE_MiniApp")
print(json.dumps(pm.get("response_model")), pm["jsonata"][:40].replace("\n", "|"))
em = next(b for b in f["config"] if b["name"] == "PARSE_External_MiniApp")
print(json.dumps({k: v for k, v in em.items() if k != "jsonata"})[:300])
print(f["tree"][:900])
