# -*- coding: utf-8 -*-
"""R21 (SO LEITURA): logs de execucao do 8923 (o que o Painel enviou ao abrir o embed) + tempo do GET/POST."""
import sys, json, time, re, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from _dm_conn import login, _req, HOST_ENV
import dm_deploy as dd
t = login()
chave = sys.argv[1] if len(sys.argv) > 1 else "8923"
r = _req(HOST_ENV + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % chave,
         headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"})
try:
    j = json.loads(r); rows = j.get("root") or []
except Exception:
    print("logs raw:", r[:500]); rows = []
print("logs:", len(rows))
ctx = ssl.create_default_context()
for x in rows[:12]:
    desc = re.sub(r"<[^>]+>", " ", x.get("Descricao") or "")
    links = re.findall(r'href="([^"]+)"', (x.get("Descricao") or "").replace("\\/", "/"))
    print(x.get("Data"), x.get("Hora"), x.get("Acao"), desc[:80].strip())
    for u in links:
        if "log.info" in u :
            try:
                b = urllib.request.urlopen(u, context=ctx, timeout=30).read().decode("utf-8", "replace")
                b = re.sub(r"[A-Za-z0-9_\-]{30,}", lambda m: m.group(0)[:4] + "...", b)
                open("r20_inv/log_%s.txt" % x.get("Hora").replace(":", ""), "w", encoding="utf-8").write(b)
                print("    log maestro (%d):" % len(b), re.sub(r"\s+", " ", b)[:900])
            except Exception as e:
                print("    log.info falhou", e)
        if "request.info" in u:
            try:
                b = urllib.request.urlopen(u, context=ctx, timeout=30).read().decode("utf-8", "replace")
                b = re.sub(r"[A-Za-z0-9_\-]{30,}", lambda m: m.group(0)[:4] + "...", b)
                print("    request:", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", b))[:700])
            except Exception as e:
                print("    request.info falhou", e)
d, f, _ = dd.pull(chave, t)
for nome, url, data in (("GET", d["TMaestro"]["TokenGet"], None), ("POST {}", d["TMaestro"]["Token"], b"{}")):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {}, method="POST" if data else "GET")
        b = urllib.request.urlopen(req, context=ctx, timeout=120).read().decode("utf-8", "replace")
        print(nome, "%.1fs" % (time.time() - t0), len(b), b[:90].replace("\n", " "))
    except Exception as e:
        print(nome, "falhou %.1fs" % (time.time() - t0), repr(e)[:200])

