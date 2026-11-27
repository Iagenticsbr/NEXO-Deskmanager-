import json
f = json.load(open("live/8784.json", encoding="utf-8"))
b = next(x for x in f["config"] if x["name"] == "PARSE_SalvarComprador")
open("p16_out.txt", "w", encoding="utf-8").write(json.dumps(b.get("response_model")) + "\n" + b["jsonata"])
print(json.dumps(f.get("constants"), ensure_ascii=False)[:600])
print([x["name"] for x in f["config"] if x["name"] == "BEGIN_init"], json.dumps(next(x for x in f["config"] if x["name"] == "BEGIN_init")))
