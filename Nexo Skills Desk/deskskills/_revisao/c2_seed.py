import sys, json, requests, datetime
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, HOST_API, _req
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
HDR = {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
j = json.loads(_req(HOST_API + "/TablesCMaestro", data="Chave=000042&OrigemID=&App=Panel", headers=HDR, method="POST"))
print("colunas 42:", [(c.get("name"), c.get("label")) for c in j.get("TColunas", [])])
# comprador existente na tabela 28
r = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": 1365}, timeout=20).json()
row28 = r.get("TTableMaestro") or {}
print("tabela28[1365]:", {k: row28.get(k) for k in ("Campo26", "Campo27", "Campo28", "Campo29")})
agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def seed(email, nome, op, perfis):
    row = {"Chave": "", "Campo26": email, "Campo27": nome, "Campo28": str(op), "Campo29": json.dumps(perfis), "Campo30": "S", "Campo31": agora, "Campo32": "seed-revisao"}
    rr = requests.put("https://api.desk.ms/TablesMaestro42", headers=H, json={"TTableMaestro": row}, timeout=30)
    print("seed", email, rr.status_code, rr.text[:60])
if "--seed" in sys.argv:
    seed("ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno", 4, ["master", "comprador", "gestor"])
    if row28.get("Campo28"):
        seed(row28["Campo28"].strip().lower(), row28.get("Campo27", ""), row28.get("Campo26", ""), ["comprador"])
rl = requests.post("https://api.desk.ms/TablesMaestro42/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
print("lista:", rl.status_code, [(x.get("Chave"), x.get("Campo26"), x.get("Campo29")) for x in (rl.json() or {}).get("root", [])])
