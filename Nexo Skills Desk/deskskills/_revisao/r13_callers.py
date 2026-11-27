import re, json, sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
# 1) como as telas 8195 e 8162 chamam o backend (ctx?)
for ch, nome in (("8195", "RFQ"), ("8162", "Alcada")):
    d, f, t = dd.pull(ch)
    h = {b["name"]: b for b in f["config"]}["PARSE_Page_Html"]["jsonata"]
    print("=====", ch, nome, "html", len(h))
    for m in re.finditer(r"(async )?function api\([^)]*\)\{.{0,420}", h):
        print("api():", m.group(0)[:420].replace("\n", " "))
    cands = sorted(set(re.findall(r"acao:\\?'([A-Za-z_]+)\\?'", h)))
    print("acoes chamadas pela tela:", cands)
    print("envia ctx?", "ctx:" in h, "|", len(re.findall(r"ctx", h)), "ocorrencias de 'ctx'")
# 2) 8162.Aprovar: quem e o aprovador gravado e ha anti auto-aprovacao?
d, f, t = dd.pull("8162")
b = {x["name"]: x for x in f["config"]}
code = b["PARSE_Aprovar_RC"]["jsonata"]
print("\n== 8162 Aprovar_RC: trechos sobre aprovador/solicitante ==")
for ln in code.split("\n"):
    if re.search(r"aprovador|solicit|Campo50|Campo51|Campo32|nome_aprov|begin\.get|b\.get", ln, re.I):
        print("  ", ln.strip()[:200])
