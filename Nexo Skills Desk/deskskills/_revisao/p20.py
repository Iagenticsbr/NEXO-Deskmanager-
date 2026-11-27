import json
f = json.load(open("live/8784.json", encoding="utf-8"))
t = f["tree"]
print(type(t).__name__, json.dumps(t, ensure_ascii=False)[:3500])
