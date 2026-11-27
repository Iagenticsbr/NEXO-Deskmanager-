import re, base64, sys
t = open(sys.argv[1], encoding="utf-8").read()
b = re.findall(r'data-b64="([^"]*)"', t)[0]
print(base64.b64decode(b).decode("utf-8", "replace")[:3000])
