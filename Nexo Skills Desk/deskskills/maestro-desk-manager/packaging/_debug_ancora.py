import json
raw = json.load(open("backups/IAG-181-P3-8195-20261002T040406/maestro-8195-pre.json", encoding="utf-8"))
fluxo = json.loads(raw["TMaestro"]["Fluxo"])
blocos = {b["name"]: b for b in fluxo["config"]}
jz = blocos["PARSE_Page_Html"]["jsonata"]

idx = jz.find("margin:2px 0 0\">'+esc(s.motivo||'')")
print("=== SUG ===")
print(repr(jz[idx-20:idx+140]))

idx2 = jz.find("Resultados da busca")
print("=== FUNCS ===")
print(repr(jz[idx2:idx2+260]))
