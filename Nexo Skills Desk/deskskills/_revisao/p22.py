import re
s = open("live/8784__PARSE_Page_Html.txt", encoding="utf-8").read()
i = s.find("<body")
out = s[i:i+6500]
out += "\n\n=====FUNCS=====\n" + ", ".join(re.findall(r"function (\w+)\(", s))
m = re.search(r"<style>(.*?)</style>", s, re.S)
out += "\n\n=====CSS=====\n" + m.group(1)[:3500]
open("p22_out.txt", "w", encoding="utf-8").write(out)
