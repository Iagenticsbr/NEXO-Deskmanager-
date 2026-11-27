import re, sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
for ch in ("8195", "8704", "8784", "8238"):
    d, f, t = dd.pull(ch)
    print("=====", ch)
    for b in f["config"]:
        code = b.get("jsonata", "") or ""
        if "nx_masters" in code:
            linhas = [ln.strip()[:170] for ln in code.split("\n") if "masters" in ln]
            print("  ", b["name"], "-> usa nx_masters:", len(linhas), "linha(s)")
            for ln in linhas[:5]:
                print("      ", ln)
