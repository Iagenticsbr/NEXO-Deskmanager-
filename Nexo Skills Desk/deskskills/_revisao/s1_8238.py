import json, re, sys
d = json.load(open(r"C:\Users\Bueno\Documents\deskskills\backups_desk\iagentics-20261015T185244\maestros\8238-NEXO.json", encoding="utf-8"))
fl = json.loads(d["TMaestro"]["Fluxo"])
B = {b["name"]: b for b in fl["config"]}
out = []
app = B["PARSE_App"]["jsonata"]
sh = B["PARSE_External_MiniApp"]["jsonata"]
mini = B["PARSE_MiniApp"]["jsonata"]
cfg = B["PARSE_Config"].get("jsonata", "")
out.append("CONSTS: " + str([(c["key"], len(c["value"])) for c in fl["constants"]]))
out.append("PARSE_Config: " + cfg[:1500])
out.append("IF_MiniApp: " + json.dumps(B["IF_MiniApp"], ensure_ascii=False)[:400])
for nome, s, pats in (("APP", app, [r"def verify_context|def sign_context|context_token", r'action ==|acao ==|elif action|ACTIONS', r"^resultado|^response"]),
                      ("MINI", mini, [r"context_token|nx_b64|def build_nx|sign_context", r"maestro_url|MAESTRO_URL"]),
                      ("SHELL", sh, [r"fetch\(|XMLHttpRequest|function api\(|function post\(", r"NX\.(url|tk|ctx)", r"brandx"])):
    out.append("\n######## %s %d" % (nome, len(s)))
    for p in pats:
        ms = list(re.finditer(p, s, re.M))
        out.append("## %s -> %d" % (p, len(ms)))
        for m in ms[:4]:
            out.append("@%d: %s" % (m.start(), s[max(0, m.start() - 300):m.start() + 500]))
open(r"C:\Users\Bueno\Documents\deskskills\_revisao\s1_8238_ch.txt", "w", encoding="utf-8").write("\n".join(out))
