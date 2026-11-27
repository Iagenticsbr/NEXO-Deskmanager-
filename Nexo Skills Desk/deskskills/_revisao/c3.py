import sys, json, requests, urllib.parse
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
t = login()
row = {"Chave": "", "Campo26": "x@x", "Campo27": "x", "Campo28": "1", "Campo29": "[]", "Campo30": "S", "Campo31": "", "Campo32": ""}
F = {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
for name, kw in [
    ("form Dados PUT", dict(method="PUT", data="Dados=" + urllib.parse.quote(json.dumps({"TTableMaestro": row})) + "&Menu=TablesMaestro&App=Panel", headers=F)),
    ("form Dados POST", dict(method="POST", data="Dados=" + urllib.parse.quote(json.dumps({"TTableMaestro": row})) + "&App=Panel", headers=F)),
    ("json POST", dict(method="POST", json={"TTableMaestro": row}, headers={"Authorization": t})),
]:
    r = requests.request(url="https://api.desk.ms/TablesMaestro42", timeout=30, **kw)
    print(name, r.status_code, r.text[:160])
