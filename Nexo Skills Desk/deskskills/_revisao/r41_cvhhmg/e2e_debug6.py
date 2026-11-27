# -*- coding: utf-8 -*-
"""SO LEITURA: onde o 98277 (EmpacotarOC) grava a OC no cvhhmg x 8495 no iagentics."""
import sys, json, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
def info(A, ch):
    d, f = A.pull(ch)
    s = json.dumps(f, ensure_ascii=False).replace('\\"', '"').replace("\\n", "\n")
    refs = sorted(set(re.findall(r"TablesMaestro\d+", s)))
    cst = {c["key"]: c["value"] for c in f.get("constants", []) if re.search(r"(?i)table|oc", c["key"])}
    i = s.find("def empacotar_oc") if "def empacotar_oc" in s else s.find("EmpacotarOC")
    trecho = s[i:i + 200] if i >= 0 else ""
    oc = [m.group(0)[:200] for m in re.finditer(r".{0,120}(chaveOC|OC Gerada).{0,80}", s)][:6]
    return refs, cst, oc
for nome, ch in (("iagentics", "8495"), ("cvhhmg", "98277")):
    A = Amb(nome); A.login()
    refs, cst, oc = info(A, ch)
    print("=====", nome, ch, "\n tables:", refs, "\n consts:", json.dumps(cst, ensure_ascii=False)[:600])
    for x in oc: print("  ", x.replace("\n", " "))
