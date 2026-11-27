import re, sys, json, glob
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8704")
b = {x["name"]: x for x in f["config"]}
code = b["PARSE_Resumo"]["jsonata"]
print("PARSE_Resumo", len(code), "bytes")
print("\n".join(code.split("\n")[:22]))
print("...")
# quem chama Resumo?
print("\n== chamadas a acao Resumo nas paginas/arquivos ==")
for p in glob.glob(r"live\*.html") + glob.glob(r"live\*.txt"):
    s = open(p, encoding="utf-8", errors="ignore").read()
    if re.search(r"acao\s*[:=]\s*['\"]Resumo['\"]", s):
        print("  ", p)
for ch in ("8238", "8784", "8195", "8162"):
    dd2, ff, _ = dd.pull(ch)
    for bb in ff["config"]:
        if re.search(r"acao\s*[:=]\s*\\?['\"]Resumo\\?['\"]", bb.get("jsonata", "") or ""):
            print("   Maestro", ch, "bloco", bb["name"])
print("8704 page:", len(re.findall(r"acao:'Resumo'", b["PARSE_Page_Html"]["jsonata"])), "chamada(s) | envia ctx:", "acao:'Resumo',ctx:ctx()" in b["PARSE_Page_Html"]["jsonata"])
