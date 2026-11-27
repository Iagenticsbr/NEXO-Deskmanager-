import json, sys, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
j = json.load(open("r13_matriz_acoes.json", encoding="utf-8"))
print("== 8784: acao | nivel | grava | email ==")
for r in sorted([x for x in j["acoes"] if x["maestro"] == "8784"], key=lambda z: (z["nivel"], z["acao"])):
    print("  %-14s %-34s grava=%-5s mail=%s" % (r["nivel"], r["acao"], r["grava"], r["email"]))
print("\n== 8704 / 8195 / 8474 ==")
for r in [x for x in j["acoes"] if x["maestro"] in ("8704", "8195", "8474")]:
    print("  %s.%-24s nivel=%-12s grava=%s" % (r["maestro"], r["acao"], r["nivel"], r["grava"]))
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
print("\nCST_NX_MASTERS =", C["CST_NX_MASTERS"])
H = {"Authorization": tok, "Content-Type": "application/json"}
ev = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "PERFIL:", "Ativo": "1"}, timeout=60).json().get("root", [])
ult = {}
for x in sorted([e for e in ev if e.get("Campo27") == "PerfilAcesso"], key=lambda z: (str(z.get("Campo29", "")), int(z.get("Chave") or 0))):
    try:
        ult[x["Campo26"]] = json.loads(x.get("Campo31") or "{}")
    except Exception:
        pass
print("\n== perfis cadastrados (Table 21 PERFIL:) ==")
for k, v in ult.items():
    print("  %-46s ativo=%s perfis=%s alias=%s" % (k, v.get("ativo", "S"), v.get("perfis"), v.get("alias")))
