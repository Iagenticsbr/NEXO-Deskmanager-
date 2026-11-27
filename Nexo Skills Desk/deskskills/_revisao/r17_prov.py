import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8451")
c = {x["name"]: x for x in f["config"]}["PARSE_Provisionar_Fornecedor"]["jsonata"]
open("live/8451_Provisionar.py.txt", "w", encoding="utf-8").write(c)
L = c.split("\n")
print("\n".join("%3d %s" % (i, L[i]) for i in range(62, 100)))
print("....")
print("\n".join("%3d %s" % (i, L[i]) for i in range(236, min(len(L), 275))))
