import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8451")
by = {b["name"]: b for b in f["config"]}
for b in f["config"]:
    if b["name"].startswith("CASE_"):
        print(b["name"], "->", b.get("statement"))
c = by["PARSE_Provisionar_Fornecedor"]["jsonata"]
print("\nProvisionar: linhas com Table 6 / chave_cliente / Campo29 / Campo30:")
for ln in c.split("\n"):
    if re.search(r"TablesMaestro6|chave_cliente|\"Campo29\"|\"Campo30\"|Campo28", ln):
        print("   ", ln.strip()[:200])
d2, f2, _ = dd.pull("8195")
h = {b["name"]: b for b in f2["config"]}["PARSE_Page_Html"]["jsonata"]
print("\nfront: chamadas ao 8451 (W51):")
for m in re.finditer(r"api\(W51,\{acao:'([^']+)'", h):
    print("   ", m.group(1), "->", h[max(0, m.start() - 160):m.start()].replace("\n", " ")[-150:])
i = h.find("Sugerir Fornecedores")
print("\nSugerir no front:", i)
print(h[max(0, i - 700):i + 900])
