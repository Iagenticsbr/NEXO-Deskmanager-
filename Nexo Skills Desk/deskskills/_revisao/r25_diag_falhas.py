# -*- coding: utf-8 -*-
"""R25 (SO LEITURA): diagnostico das 2 falhas do Nexo Manager (8451 HTTP_Enviar_Convite_RFQ / 8731 PARSE_Page_Html).
Uso: python r25_diag_falhas.py <amb> <chave> [n]"""
import sys, re, json, os, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb(sys.argv[1]); A.login()
ch = sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 15
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r25_live"); os.makedirs(out, exist_ok=True)
d, fl = A.pull(ch)
json.dump(fl, open(os.path.join(out, "%s_%s_fluxo.json" % (A.nome, ch)), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("MAESTRO", ch, d["TMaestro"].get("Nome"), "| blocos:", len(fl.get("config") or []), "| cron:", fl.get("cron"))
r = requests.post(A.host + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % ch,
                  headers={"Authorization": A.tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}).json()
rows = r.get("root") or []
print("logs:", len(rows))
for i, x in enumerate(rows[:n]):
    desc = (x.get("Descricao") or "").replace("\\/", "/")
    st = re.sub(r"<.*", "", desc).strip()[:40]
    u = [l for l in re.findall(r'href="([^"]+)"', desc) if "log.info" in l]
    txt = ""
    if u:
        try:
            txt = re.sub(r"\s+", " ", requests.get(u[0], timeout=20).text)
        except Exception as e:
            txt = "ERRO %s" % e
    open(os.path.join(out, "%s_%s_log%02d.txt" % (A.nome, ch, i)), "w", encoding="utf-8").write(txt)
    print(x.get("Data"), x.get("Hora"), st, "| len", len(txt))
