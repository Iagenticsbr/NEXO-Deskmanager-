import re, json
f = json.load(open("live/8195.json", encoding="utf-8"))
s = next(b for b in f["config"] if b["name"] == "PARSE_Dossie")["jsonata"]
for m in re.finditer(r"_rows\(H, 28\)|chave_op|categorias_comp|outra categoria|acesso", s):
    print(m.start(), s[max(0, m.start()-120): m.start()+420].replace("\n", " "))
    print("--")
    break
i = s.find("_rows(H, 28)")
open("p29_out.txt", "w", encoding="utf-8").write(s[i-300:i+1800])
