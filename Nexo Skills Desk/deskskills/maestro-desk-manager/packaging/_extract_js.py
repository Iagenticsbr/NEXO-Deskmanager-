import re
html = open("_form_template.html", encoding="utf-8").read()
# pega tudo entre <script> e </script> (o template tem só 1 bloco script)
m = re.search(r"<script>(.*)</script>", html, re.S)
js = m.group(1)
# neutraliza placeholders __X_JSON__ que nao sao JS validos por si
js = re.sub(r"__[A-Z_]+_JSON__", "null", js)
open("_form_js_check.js","w",encoding="utf-8").write(js)
print("JS_LEN", len(js))
