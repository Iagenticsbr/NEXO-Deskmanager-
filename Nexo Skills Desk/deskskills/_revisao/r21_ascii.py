import os
AQUI = os.path.dirname(os.path.abspath(__file__))
for k in ("8704", "8923"):
    t = open(os.path.join(AQUI, "r20_inv", "served_%s.html" % k), encoding="utf-8").read()
    na = sorted(set(c for c in t if ord(c) > 127))
    print(k, len(t), "nao-ASCII:", [hex(ord(c)) for c in na][:20], "max", max(map(ord, t)))
