# -*- coding: utf-8 -*-
"""R24 (SO LEITURA): formato do /Logs/lista (paginacao, campos, como aparece erro) em varios Maestros."""
import sys, json, re, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, _req, HOST_ENV
t = login()
def logs(ch, extra=""):
    raw = _req(HOST_ENV + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=%s&Aba=Aba4Maestro&App=Panel" % (ch, extra),
               headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"})
    return json.loads(raw)
for ch in ("8784", "8162", "8451", "8495", "8238"):
    j = logs(ch)
    rows = j.get("root") or []
    print(ch, "keys:", list(j.keys()), "total:", j.get("total"), "linhas:", len(rows),
          "| datas:", rows[-1].get("Data") if rows else "", "->", rows[0].get("Data") if rows else "",
          "| status:", dict(collections.Counter(re.sub(r"<.*", "", x.get("Descricao") or "").strip()[:25] for x in rows)), "| Acao:", dict(collections.Counter(x.get("Acao") for x in rows)))
    ruins = [x for x in rows if not (x.get("Descricao") or "").startswith("Sucesso")]
    for x in ruins[:2]:
        print("   NAO-SUCESSO:", x.get("Data"), x.get("Hora"), re.sub(r"<[^>]+>", " ", x.get("Descricao") or "")[:200])
j2 = logs("8784", "2")
print("pagina Extra=2:", len(j2.get("root") or []), (j2.get("root") or [{}])[0].get("Hora"))
