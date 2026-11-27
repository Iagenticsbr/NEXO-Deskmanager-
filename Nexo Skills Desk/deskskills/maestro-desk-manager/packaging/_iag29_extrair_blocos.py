import json
d = json.load(open("_iag29_8238_atual.json", encoding="utf-8"))
blocos = {b["name"]: b for b in d["config"]}
for nome, b in blocos.items():
    j = b.get("jsonata", "") or ""
    if "numero_cotacoes" in j or "justificativa" in j.lower():
        with open("_iag29_bloco_%s.txt" % nome, "w", encoding="utf-8") as f:
            f.write(j)
        print(nome, "-> salvo, len=", len(j), "| tem numero_cotacoes:", "numero_cotacoes" in j, "| tem justificativa:", "justificativa" in j.lower())
