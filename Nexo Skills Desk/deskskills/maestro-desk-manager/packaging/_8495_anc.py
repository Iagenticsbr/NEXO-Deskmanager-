import json, glob
f = json.loads(json.load(open(sorted(glob.glob("backups/IAG-42-P4-8495-*/maestro-8495.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
out = []
hb = next(x for x in f["config"] if x["name"] == "HTTP_Email_Negociacao")
rq = hb["request"]
out.append("REQUEST is_str=%s" % isinstance(rq, str))
out.append(rq if isinstance(rq, str) else json.dumps(rq, ensure_ascii=False))
src = next(x for x in f["config"] if x["name"] == "PARSE_EnviarNegociacao")["jsonata"]
i = src.find('"assunto": assunto_in')
out.append("--- out assunto @ %d ---" % i)
out.append(repr(src[i-50:i+50]))
j = src.find("assunto_in = str(b.get")
out.append("--- assunto_in def @ %d ---" % j)
out.append(repr(src[j:j+70]))
# onde rfq e' definido
k = src.find('rfq = str(c.get')
out.append("--- rfq def @ %d ---" % k)
out.append(repr(src[k:k+50]))
open("_8495_anc.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
