import re, json
f = json.load(open("live/8195.json", encoding="utf-8"))
s = next(b for b in f["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
for m in re.finditer(r"acao:\s*'Dossie'", s):
    print(m.start(), s[max(0, m.start()-40): m.start()+70].replace("\n", " "))
print(s.count("async function abrirDossie(rfq){"), s.count("el('vazio_rfqs').style.display=lista.length?'none':'block';"))
