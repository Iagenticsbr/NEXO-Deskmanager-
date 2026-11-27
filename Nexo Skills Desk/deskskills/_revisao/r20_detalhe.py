# -*- coding: utf-8 -*-
"""R20 (SO LEITURA): detalhe de embeds/crons/tables e varredura de referencias nos 16 Maestros. Nao imprime segredos."""
import sys, os, json, re, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from _dm_conn import login, raw_post, api_post, HOST_ENV, PREFIXO
import dm_deploy as dd
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_inv")
tok = login()
inv = json.load(open(os.path.join(OUT, "listas.json"), encoding="utf-8"))
def um(ep, chave):
    raw = raw_post(tok, ep, {"Chave": chave, "OrigemID": "", "App": "Panel"}, host=HOST_ENV)
    try: return json.loads(raw)
    except Exception: return {"raw": raw[:300]}
def mask(s):
    return re.sub(r"[A-Za-z0-9_\-]{24,}", lambda m: m.group(0)[:4] + "…(%d)" % len(m.group(0)), str(s))

print("== EMBEDS")
for e in inv["/EmbedMaestro"]["root"]:
    d = um("/EmbedMaestro", e["Chave"])
    t = d.get("TEmbedMaestro", d)
    print(" ", e["Chave"], {k: mask(v)[:80] for k, v in t.items() if k in ("Titulo", "CodMaestro", "App", "NomeMenuPortal", "NomeMenuOper", "NomeAbaOper", "Modal", "OrdemMenuOper")}, "| outras chaves:", [k for k in d.keys()])
print("== CRONS")
for c in inv["/CronMaestro"]["root"]:
    d = um("/CronMaestro", c["Chave"])
    t = d.get("TCronMaestro", {})
    req = {}
    try: req = json.loads(t.get("Request") or "{}")
    except Exception: pass
    print(" ", c["Chave"], t.get("Nome"), "Tipo", t.get("Tipo"), "CodMaestro", t.get("CodMaestro"), "| url:", mask(req.get("url")), "| headers:", [h.get("key") for h in (req.get("header") or [])], "| body keys:", list((req.get("body") or {}).keys()) if isinstance(req.get("body"), dict) else type(req.get("body")).__name__, "| timer:", (d.get("TCron") or {}).get("Timer"), (d.get("TCron") or {}).get("Ativar"), "| RM:", mask(t.get("ResponseModel"))[:120])
print("== TABLES: colunas contiguas?")
for t in inv["/TablesCMaestro"]["root"]:
    d = um("/TablesCMaestro", t["Chave"])
    cols = [c.get("name") for c in d.get("TColunas") or []]
    nums = [int(c[5:]) for c in cols if c and c.startswith("Campo")]
    esperado = list(range(26, 26 + len(nums)))
    json.dump(d, open(os.path.join(OUT, "table_%s.json" % t["Chave"]), "w", encoding="utf-8"), ensure_ascii=False)
    print("  %s %-38s cols=%2d %s tipos=%s perms=%s" % (t["Chave"], t.get("Titulo"), len(cols), "OK" if nums == esperado else "GAPS %s" % nums, dict(collections.Counter(c.get("type") for c in d.get("TColunas") or [])), [p.get("CodPerfil") for p in d.get("TPerms") or []]))
print("== MAESTROS: referencias")
ids = [int(m["Chave"]) for m in inv["/Maestro"]["root"]] + [8162]
ids = sorted(set(ids))
refs = {}
for k in ids:
    d, f, tok = dd.pull(k, tok)
    tm = d["TMaestro"]
    json.dump(d, open(os.path.join(OUT, "maestro_%s.json" % k), "w", encoding="utf-8"), ensure_ascii=False)
    txt = json.dumps(f, ensure_ascii=False)
    tabs = sorted(set(int(x) for x in re.findall(r"TablesMaestro(\d+)(?!\d)", txt)))
    tid_vars = sorted(set(re.findall(r"\b(\w*TID\w*)\s*=\s*(\d+)", txt)))
    pct = len(re.findall(r"TablesMaestro%d", txt))
    hooks = sorted(set(re.findall(r"%s\.(\d{4,5})\.[A-Za-z0-9]{20,}" % PREFIXO, txt)))
    hosts = sorted(set(re.findall(r"https?://([a-z0-9\-]+)\.desk\.ms", txt)))
    crons = sorted(set(re.findall(r"CRON_[A-Za-z0-9_]+", txt)))
    consts = [c.get("key") for c in f.get("constants") or []]
    print("  %s %-40s tabs=%s tidvars=%s pct%%d=%d hooks->%s hosts=%s crons=%s consts=%d %s" % (k, tm.get("Nome")[:40], tabs, tid_vars, pct, hooks, hosts, crons, len(consts), consts[:12]))
