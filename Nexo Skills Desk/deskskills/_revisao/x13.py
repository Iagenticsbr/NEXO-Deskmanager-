import re, io
from dm_deploy import pull
d, f, t = pull("8195")
h = {b["name"]: b for b in f["config"]}["PARSE_Page_Html"]["jsonata"]
o = io.open("x13_out.txt", "w", encoding="utf-8")
for pat in (r"\.rfq-card[^{]*\{[^}]*\}", r"\.rfq-grid[^{]*\{[^}]*\}", r"\.pill[^{]*\{[^}]*\}", r"\.chip[^{]*\{[^}]*\}", r"\.topbar[^{]*\{[^}]*\}", r"\.filtros?[^{]*\{[^}]*\}", r"\.st-[a-z]+[^{]*\{[^}]*\}", r"\.rc-[a-z-]+[^{]*\{[^}]*\}"):
    for m in re.finditer(pat, h):
        o.write(m.group(0)[:400] + "\n")
i = h.find('class="rfq-card')
o.write("\n---HTML---\n" + h[i - 300:i + 900] + "\n")
i = h.find("function renderLista")
o.write("\n---JS---\n" + h[i:i + 2200] + "\n")
o.close()
