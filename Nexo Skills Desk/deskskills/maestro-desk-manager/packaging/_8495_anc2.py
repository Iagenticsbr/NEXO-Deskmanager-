import json, glob
f = json.loads(json.load(open(sorted(glob.glob("backups/IAG-42-P4-8495-*/maestro-8495.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
src = next(x for x in f["config"] if x["name"] == "PARSE_EnviarNegociacao")["jsonata"]
a = '"assunto": assunto_in'
b = 'smtpFrom": s["from"], "smtpPorta": s["porta"]'
print("assunto count:", src.count(a))
print("smtpFrom tail count:", src.count(b))
i = src.find(b)
print("tail:", repr(src[i:i+70]))
