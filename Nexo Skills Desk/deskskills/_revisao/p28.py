import json
f = json.load(open("live/8784.json", encoding="utf-8"))
b = next(x for x in f["config"] if x["name"] == "PARSE_RemoverComprador")
open("p28_rem.txt", "w", encoding="utf-8").write(b["jsonata"] + "\n\n" + json.dumps(b["response_model"]))
