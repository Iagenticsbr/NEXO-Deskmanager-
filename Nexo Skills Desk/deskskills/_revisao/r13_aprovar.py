import re, json, sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8162")
b = {x["name"]: x for x in f["config"]}
code = b["PARSE_Aprovar_RC"]["jsonata"]
lines = code.split("\n")
print("linhas:", len(lines))
for i, ln in enumerate(lines[:60]):
    print("%3d %s" % (i, ln.rstrip()[:230]))
print("\n--- onde smtpSenha e preenchido ---")
for i, ln in enumerate(lines):
    if "smtpSenha" in ln:
        print(i, ln.strip()[:200])
print("\nresponse_model:", json.dumps(b["PARSE_Aprovar_RC"].get("response_model"))[:400])
print("\narvore (trecho Aprovar):")
for p in f["tree"].split(";"):
    if "Aprovar" in p:
        print("  ", p[-160:])
