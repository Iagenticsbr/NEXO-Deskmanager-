# -*- coding: utf-8 -*-
"""R25 (SO LEITURA): amostra de datas e volumes das Tables de uso no iagentics."""
import sys, json, collections, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics"); A.login()
H = {"Authorization": A.tok, "Content-Type": "application/json"}
for n, campos in ((1, ["Campo34", "Campo32", "Campo33", "Campo37", "Campo30"]), (6, ["Campo36", "Campo37", "Campo34"]), (7, ["Campo32", "Campo33", "Campo37"]),
                  (11, ["Campo37", "Campo41", "Campo35"]), (20, ["Campo29"]), (21, ["Campo29", "Campo27", "Campo28"]), (26, ["Campo35", "Campo33"]), (10, ["Campo30", "Campo29"])):
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=60)
    j = r.json() if r.status_code == 200 else {}
    rows = j.get("root") or [] if isinstance(j, dict) else []
    print("T%d linhas=%d total=%s erro=%s" % (n, len(rows), j.get("total") if isinstance(j, dict) else "", (j.get("erro") if isinstance(j, dict) else "")))
    for c in campos:
        vals = [str(x.get(c) or "") for x in rows]
        print("   %s ex=%s" % (c, [v[:40] for v in vals[:3]]), "| distintos:", len(set(vals)), (dict(collections.Counter(vals).most_common(8)) if c in ("Campo33", "Campo27", "Campo34", "Campo35", "Campo29") and len(set(vals)) < 60 else ""))
