# -*- coding: utf-8 -*-
"""R21: diagnostico (SO LEITURA) do embed 000014 do migrador que nao carrega no Painel.
Compara com os demais embeds e confere o Maestro 8923 (Token/TokenGet, resposta do GET)."""
import sys, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from _dm_conn import login, api_post, HOST_ENV
import dm_deploy as dd

tok = login()
r = json.loads(api_post(tok, "/EmbedMaestro/lista", {"Pesquisa": "", "Ativo": "", "Ordem": []}, extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV))
rows = r.get("root") or []
print("embeds:", len(rows))
CAMPOS = None
for x in rows:
    if CAMPOS is None:
        CAMPOS = list(x.keys()); print("campos:", CAMPOS)
    print(json.dumps({k: x.get(k) for k in x}, ensure_ascii=True)[:600])

from _dm_conn import raw_post
for ch in ("000014", "000013", "000012"):
    raw = raw_post(tok, "/EmbedMaestro", {"Chave": ch, "OrigemID": "", "App": "Panel"}, host=HOST_ENV)
    try:
        j = json.loads(raw); t = j.get("TEmbedMaestro", j)
        cod = t.get("CodMaestro")
        print("\nEMBED", ch, json.dumps({k: v for k, v in t.items()}, ensure_ascii=True)[:900], "| chaves resp:", list(j.keys()))
        try:
            dm, fm, _ = dd.pull(str(cod), tok); tm = dm["TMaestro"]
            print("   maestro", cod, "Publicado", tm.get("Publicado"), "Modal", tm.get("Modal"), "Privado", tm.get("Privado"), "PermPerf", repr(tm.get("PermPerf")), "Ativo", tm.get("Ativo"), "Versao", tm.get("Versao"),
                  "blocos", [b.get("name") for b in fm.get("config") or []][:8], "tree", (fm.get("tree") or "")[:300])
        except Exception as e:
            print("   pull maestro falhou", repr(e)[:200])
    except Exception:
        print("EMBED", ch, "raw:", raw[:300])

d, f, _ = dd.pull("8923", tok)
m = d["TMaestro"]
print("\nMaestro 8923:", {k: (v if k not in ("Fluxo",) else "...") for k, v in m.items() if not isinstance(v, (dict, list))})
for k in ("Token", "TokenGet"):
    u = m.get(k) or ""
    print(k, u[:60] + "...")
try:
    with urllib.request.urlopen(m["TokenGet"], context=ssl.create_default_context(), timeout=90) as resp:
        body = resp.read().decode("utf-8", "replace")
        print("GET status", resp.status, "ct", resp.headers.get("Content-Type"), "bytes", len(body))
        print("inicio:", body[:300].replace("\n", " "))
except Exception as e:
    print("GET falhou:", repr(e)[:300])
