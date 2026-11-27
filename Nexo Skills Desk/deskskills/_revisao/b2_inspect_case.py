import json
f = json.load(open("b2_live/8495_fluxo.json", encoding="utf-8"))
by = {b["name"]: b for b in f["config"]}
for nm in ("CASE_Mapa", "PARSE_Mapa", "CASE_AprovarCotacao", "CASE_SalvarConfigRFQ"):
    b = by.get(nm)
    if b:
        shown = {k: (v if k != "jsonata" else ("<%d bytes>" % len(v))) for k, v in b.items()}
        print(nm, "=>", json.dumps(shown, ensure_ascii=False))
print("\nTREE tail:")
paths = f["tree"].split(";")
for p in paths:
    if "CASE_SalvarConfigRFQ" in p or "CASE_Mapa" in p or "CASE_AprovarCotacao" in p:
        print("  ", p)
print("\nLast 3 tree paths:")
for p in paths[-5:]:
    print("  ", p)
# config order index
names = [b["name"] for b in f["config"]]
print("\nconfig order (last 6):", names[-6:])
