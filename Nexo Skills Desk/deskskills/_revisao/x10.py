import re, io
from dm_deploy import pull
d, f, t = pull("8704")
by = {b["name"]: b for b in f["config"]}
o = io.open("x10_out.txt", "w", encoding="utf-8")
for nm in ("PARSE_Page_Html", "PARSE_Dashboards"):
    s = by[nm]["jsonata"]
    seen = set()
    for m in re.finditer(r"(cao|coes|icio|ario|egico|Visao|Negocia|iodo|ltima|ivel|encia|idade|dia\b|uario|nico)", s):
        ctx = s[max(0, m.start() - 28):m.end() + 22].replace("\n", " ")
        if ctx in seen:
            continue
        seen.add(ctx)
        o.write("%s| %s\n" % (nm[6:10], ctx))
o.close()
