import re, sys
f = sys.argv[1]
s = open(f, encoding="utf-8").read()
seen = 0
for m in re.finditer(r"(?<![\w\)\]])\?(?![\w\.\[\(\s:=]|$)|\s\?['\"<]|\?\?+|'\?'|\"\?\"|&#\?", s):
    ctx = s[max(0, m.start()-50): m.end()+40].replace("\n", " ")
    if "?token" in ctx or "?:" in ctx: continue
    print(m.start(), "::", ctx)
    seen += 1
    if seen > 40: break
