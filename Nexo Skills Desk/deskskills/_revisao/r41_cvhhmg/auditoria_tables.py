# -*- coding: utf-8 -*-
"""(1) Remove as 4 OCs de teste gravadas por engano na Table 11 do cvhhmg (so linhas OC-E2E / [TESTE REG]).
(2) SO LEITURA: compara, Maestro a Maestro, as referencias numericas a Tables (origem traduzida x destino)."""
import sys, json, re, collections, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
LOG = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))
TMAP = {int(k): int(v) for k, v in LOG["mapa"]["tables"].items()}
C = Amb("cvhhmg"); C.login(); I = Amb("iagentics"); I.login()
H = {"Authorization": C.tok, "Content-Type": "application/json"}
rows = requests.post("https://api.desk.ms/TablesMaestro11/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=60).json().get("root") or []
for x in rows:
    if str(x.get("Campo26", "")).startswith("OC-E2E") and "[TESTE REG]" in str(x.get("Campo31", "")):
        r = requests.delete("https://api.desk.ms/TablesMaestro11", headers=H, json={"Chave": str(x["Chave"])}, timeout=60)
        print("apagou T11", x["Chave"], x.get("Campo26"), r.status_code)
print("T11 agora:", requests.post("https://api.desk.ms/TablesMaestro11/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=60).json().get("total"))

PAT = re.compile(r"(?:TablesMaestro(\d+)\b)|(?:\b(_\w+|\w+_?rows|\w*table\w*)\(\s*H\s*,\s*(\d+))", re.I)
def refs(A, ch):
    d, f = A.pull(ch)
    s = json.dumps(f, ensure_ascii=False).replace('\\"', '"').replace("\\n", "\n")
    c = collections.Counter()
    for m in PAT.finditer(s):
        if m.group(1): c[("TablesMaestro", int(m.group(1)))] += 1
        else: c[(m.group(2), int(m.group(3)))] += 1
    return c
achados = {}
for o, v in LOG["mapa"]["maestros"].items():
    dst = v["chave_destino"]
    co = refs(I, o); cd = refs(C, dst)
    esperado = collections.Counter({(k[0], TMAP.get(k[1], -k[1])): n for k, n in co.items()})
    dif = {str(k): (esperado.get(k, 0), cd.get(k, 0)) for k in set(esperado) | set(cd) if esperado.get(k, 0) != cd.get(k, 0)}
    print(o, "->", dst, "OK" if not dif else "DIVERGE", dif if dif else "")
    if dif: achados[dst] = dif
json.dump(achados, open(r"C:\Users\Bueno\Documents\deskskills\_revisao\r41_cvhhmg\auditoria_tables.json", "w"), indent=1)
