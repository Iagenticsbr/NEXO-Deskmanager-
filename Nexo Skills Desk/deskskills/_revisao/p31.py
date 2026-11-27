import re
s = open("live/8197__PARSE_Page_Html.txt", encoding="utf-8").read()
print(len(s))
for key in ["api/tabela", "Modo demonstra", "DEMO", "exemplo", "Gerar Spend", "function "]:
    for m in re.finditer(key, s):
        pass
out = []
for m in re.finditer(r"api/tabela/pedidos", s):
    out.append("@%d: %s" % (m.start(), s[max(0, m.start()-700): m.start()+900]))
    break
out.append("FUNCS: " + ", ".join(re.findall(r"function (\w+)\(", s)))
i = s.find("<script")
out.append("SCRIPT_START: " + s[i:i+200])
open("p31_out.txt", "w", encoding="utf-8").write("\n\n".join(out))
