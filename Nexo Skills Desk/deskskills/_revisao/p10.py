import re
s = open("live/8195__PARSE_Page_Html.txt", encoding="utf-8").read()
i = s.find("async function abrirDossie")
j = s.find("function renderDossie")
out = s[i:i+2500] + "\n\n=====RENDERDOSSIE=====\n" + s[j:j+2500]
# modal html
k = s.find('id="dossie')
out += "\n\n=====HTML MODAL=====\n" + s[max(0,k-600):k+1800]
open("p10_out.txt", "w", encoding="utf-8").write(out)
