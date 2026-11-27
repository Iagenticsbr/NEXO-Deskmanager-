"""Roda localmente a acao Historicos (8704) contra os dados vivos (somente leitura)."""
import sys, json, time, hmac, hashlib, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r7_hist_backend as r7

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
ME = MASTERS.split(",")[0].strip()


def sign(email, nome="X"):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def run(email, dias=0):
    mem = {"BEGIN_init": {"acao": "Historicos", "dias": dias, "ctx": sign(email)}, "PARSE_ConfigNX": {"nx_secret": SECRET, "nx_masters": MASTERS},
           "PARSE_Authorization": {"Authorization": tok}}
    g = {"memoria": mem}
    exec(r7.HISTORICOS.split("\n", 1)[1], g)
    return g["resultado"]


# negativa: nao-master
r = run("sem.perfil.teste@example.com")
print("nao-master:", r.get("ok"), r.get("erro"))
assert r.get("ok") == "N"
r = run(ME, 0)
print("master:", r.get("ok"), r.get("erro"))
j = json.loads(r["dados_json"])
print("rfqs", len(j["rfqs"]), "rcs", len(j["rcs"]), "ocs", len(j["spend"]["ocs"]), "bytes", len(r["dados_json"]))
print("kpis", j["spend"]["kpis"])
print("rfq[0]", {k: j["rfqs"][0][k] for k in ("rfq", "item", "situacao", "grupo", "criada", "dias", "convidados", "propostas", "estimado", "valor_oc", "saving")})
print("grupos rfq", sorted(set(x["grupo"] for x in j["rfqs"])), "| grupos rc", sorted(set(x["grupo"] for x in j["rcs"])))
print("meses", [(m["mes"], m["rcs"], m["solicitado"], m["ocs"], m["valor_oc"]) for m in j["spend"]["por_mes"]])
r30 = json.loads(run(ME, 30)["dados_json"])
print("janela 30d: rfqs", len(r30["rfqs"]), "rcs", len(r30["rcs"]))
json.dump(j, open("r7_hist_sample.json", "w", encoding="utf-8"), ensure_ascii=False)
