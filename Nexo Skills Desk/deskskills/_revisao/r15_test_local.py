"""R15 teste local (dados vivos, leitura): periodo no /spend + master por perfil na Sala de Comando."""
import sys, json, time, hmac, hashlib, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r5_comandos_backend as r5
import r7_hist_backend as r7
import dash_backend as db

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
ME = MASTERS.split(",")[0].strip()


def sign(email, nome="X"):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def run(code, bt, cfgkey="PARSE_Config28"):
    mem = {"BEGIN_init": bt, cfgkey: {"nx_secret": SECRET, "nx_masters": MASTERS}, "PARSE_Authorization": {"Authorization": tok}}
    g = {"memoria": mem}
    exec(code.split("\n", 1)[1], g)
    return g["resultado"]


print("== /spend com periodo ==")
for q in ["/mia spend", "/spend", "/mia spend 30d", "/spend 30", "/spend 90 dias", "/spend 3 meses", "/mia spend mes", "/spend mes passado", "/spend ano", "/spend 2026", "/spend setembro", "/spend agosto", "/spend 2026-08",
          "/spend 01/08/2026 a 31/08/2026", "/spend hoje", "/spend semana", "/spend ultimos 15 dias", "/spend trimestre", "/spend xpto"]:
    r = run(r5.COMANDO2, {"comando": q, "ctx": sign(ME, "Ronaldo Bueno"), "op": "4"})
    j = json.loads(r["cmd_json"])
    if j["tipo"] == "spend":
        k = {x["l"]: x["v"] for x in j["kpis"]}
        print("%-34s -> %-28s total=%-14s RCs=%-3s OCs=%-14s graf=%d" % (q, j.get("periodo"), k["Total solicitado"], k["Requisições"], k["OCs emitidas"], len(j["graficos"])))
    else:
        print("%-34s -> %s: %s" % (q, j["tipo"], j["resposta"][:90]))
# coerencia: soma por periodo <= total
tot = lambda q: json.loads(run(r5.COMANDO2, {"comando": q, "ctx": sign(ME), "op": "4"})["cmd_json"])
a, b = tot("/spend"), tot("/spend 30d")
print("\ntodo periodo RCs=%s  30d RCs=%s" % ({x["l"]: x["v"] for x in a["kpis"]}["Requisições"], {x["l"]: x["v"] for x in b["kpis"]}["Requisições"]))

print("\n== Sala de Comando: master por perfil (Rodrigo) ==")
for rot, em in (("Ronaldo (constante)", ME), ("Rodrigo (tabela)", "rodrigo.costa@iagentics.com.br"), ("Marcos (so comprador)", "marcos.farinha@iagenticsbr.com"), ("sem perfil", "x.sem.perfil@example.com")):
    out = []
    for nome, code in (("Dashboards", db.DASHBOARDS), ("Historicos", r7.HISTORICOS)):
        r = run(code, {"acao": nome, "dias": 90, "ctx": sign(em)}, "PARSE_ConfigNX")
        out.append("%s=%s" % (nome, r.get("ok")))
    print("  %-24s %s" % (rot, " ".join(out)))
