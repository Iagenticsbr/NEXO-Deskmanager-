import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, HOST_API, _req
t = login()
HDR = {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
for ch in ["000001", "000025", "000026", "000028", "000042"]:
    j = json.loads(_req(HOST_API + "/TablesCMaestro", data="Chave=%s&OrigemID=&App=Panel" % ch, headers=HDR, method="POST"))
    tc = j.get("TTableCMaestro", {})
    print(ch, tc.get("Titulo"), "| perms:", json.dumps(j.get("TPerms"))[:300], "| keys:", {k: tc.get(k) for k in ("App", "Anexo", "Kanban", "CamposExtras", "AISearch")})
