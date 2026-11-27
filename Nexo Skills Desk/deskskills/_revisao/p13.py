import re
s = open("live/8195__PARSE_Page_Html.txt", encoding="utf-8").read()
out = []
for key in ["function renderMapaTab", "mapa_box", "function renderProp(", "function gerarMapa", "renderMapaTab("]:
    for m in re.finditer(re.escape(key), s):
        out.append("### %s @%d\n%s\n" % (key, m.start(), s[max(0, m.start()-150): m.start()+700].replace("\n", " ")))
open("p13_out.txt", "w", encoding="utf-8").write("\n".join(out))
