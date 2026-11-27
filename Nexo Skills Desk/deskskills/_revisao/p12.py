import re
s = open("live/8195__PARSE_Page_Html.txt", encoding="utf-8").read()
m = re.search(r"<style>(.*?)</style>", s, re.S)
css = m.group(1)
open("p12_css.txt", "w", encoding="utf-8").write(css)
print(len(css))
