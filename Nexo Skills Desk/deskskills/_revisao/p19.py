import re
t = open("live/8238_form_template.html", encoding="utf-8").read()
out = []
for m in re.finditer(r'id="(mia[^"]*)"', t):
    out.append("ID " + m.group(1) + " @" + str(m.start()))
for m in re.finditer(r"function (\w*[Mm]ia\w*)\(", t):
    out.append("FN " + m.group(1) + " @" + str(m.start()))
i = t.find("function miaSend")
j = t.find('class="mia-fab"')
out.append("---- fab html\n" + t[j-200:j+900].replace("\n", " "))
open("p19_out.txt", "w", encoding="utf-8").write("\n".join(out))
