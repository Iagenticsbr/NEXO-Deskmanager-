import sys, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8195")
h = {x["name"]: x for x in f["config"]}["PARSE_Page_Html"]["jsonata"]
open("live/8195_page_pre_r18.html", "w", encoding="utf-8").write(h)
for fn in ("function renderSugestoes", "async function convidarSugeridos", "async function convidarManual", "function renderForn"):
    i = h.find(fn)
    print("=====", fn, i)
    if i > -1:
        print(h[i:i + 2600])
j = h.find('id=\\"bc_categoria\\"')
j = j if j > -1 else h.find('id="bc_categoria"')
print("===== bloco de busca estruturada (HTML) =====", j)
print(h[max(0, j - 900):j + 1400])
