import sys, json, io, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import urllib.request, ssl
from _dm_conn import login
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
ctx = ssl.create_default_context()


def rows(n):
    r = urllib.request.Request("https://api.desk.ms/TablesMaestro%d/lista" % n, data=json.dumps({"Pesquisa": "", "Ativo": "1"}).encode(), headers=H, method="POST")
    return json.loads(urllib.request.urlopen(r, context=ctx, timeout=90).read().decode("utf-8", "replace")).get("root") or []


o = io.open("probe_tbl_out.txt", "w", encoding="utf-8")
for n in (1, 26, 6, 11):
    rs = rows(n)
    o.write("== Table %d: %d linhas\n" % (n, len(rs)))
    if n in (1, 26):
        col = "Campo33"
        o.write("status: %s\n" % dict(collections.Counter(str(x.get(col)) for x in rs)))
    for x in rs[:2]:
        o.write(json.dumps({k: (str(v)[:60]) for k, v in x.items() if v not in ("", None)}, ensure_ascii=False) + "\n")
o.close()
