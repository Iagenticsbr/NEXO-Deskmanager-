import sys, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging"); sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
d, f, _ = dd.pull("8784")
t = "\n".join(b.get("jsonata") or "" for b in f["config"])
for pat in (r"def _t21_put[^\n]*\n(?:.*\n){0,25}", r"requests\.put\([^\n]*TablesMaestro[^\n]*", r"def _ins[^\n]*\n(?:.*\n){0,15}"):
    for m in list(re.finditer(pat, t))[:2]:
        print("----", m.group(0)[:1500])
