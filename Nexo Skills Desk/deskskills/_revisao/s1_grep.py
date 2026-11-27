import re, sys
h = open(sys.argv[1], encoding="utf-8").read()
for p in sys.argv[2:]:
    ms = list(re.finditer(p, h))
    print("##", p, "->", len(ms))
    for m in ms[:2]:
        print("   @%d %r" % (m.start(), h[max(0, m.start() - 160):m.start() + 380]))
