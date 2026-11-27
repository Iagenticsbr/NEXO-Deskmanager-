import json, glob
f = json.loads(json.load(open(sorted(glob.glob("backups/IAG-42-P4b-8451-*/maestro-8451.json"))[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])
src = next(x for x in f["config"] if x["name"] == "PARSE_Provisionar_Fornecedor")["jsonata"]
out = []
i = src.find("assunto_email = ")
out.append("--- assunto linha ---")
out.append(repr(src[i:i+140]))
j = src.find('"smtpPorta": smtp_porta')
out.append("--- response tail ---")
out.append(repr(src[j:j+90]))
# request do bloco convite
rb = next(x for x in f["config"] if x["name"] == "HTTP_Enviar_Convite_RFQ")
out.append("--- request convite ---")
rq = rb.get("request", "")
out.append(rq if isinstance(rq, str) else json.dumps(rq, ensure_ascii=False))
open("_8451_anc.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
