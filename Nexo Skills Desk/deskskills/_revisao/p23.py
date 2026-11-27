s = open("live/8784__PARSE_Page_Html.txt", encoding="utf-8").read()
i = s.find("function onEntrarAbaAprovacoes")
out = s[i:i+1500] + "\n\n=====TAIL=====\n" + s[-900:]
j = s.find("function carregarPendenciasAprovador")
out += "\n\n=====CARREGAR=====\n" + s[j:j+1600]
open("p23_out.txt", "w", encoding="utf-8").write(out)
