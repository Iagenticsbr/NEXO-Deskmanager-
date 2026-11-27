# -*- coding: utf-8 -*-
"""Exporta o que esta publicado no Desk (so leitura) para as pastas do projeto:
maestros/publicado/<chave>_<nome>.json, tables/estrutura/<tid>_<titulo>.json, embeds/embed_<chave>.json, crons/<chave>_<nome>.json.
Segredos (chaves de API do cron de autenticacao) sao mascarados."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ, ESTADO, carregar
st = carregar(ESTADO)
A = Amb(); A.login()
nome_arq = lambda s: re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
for d in ("maestros/publicado", "tables/estrutura", "crons"):
    os.makedirs(os.path.join(RAIZ, d), exist_ok=True)
for k, ch in st["maestros"].items():
    d, f = A.pull(ch)
    t = d["TMaestro"]
    for b in f.get("config") or []:  # o codigo publicado contem o segredo HMAC do app: nao exportar em claro
        if "jsonata" in b and len(b["jsonata"]) > 2000:
            b["jsonata"] = "<codigo montado por tools/deploy.py a partir de maestros/%s.py (%d bytes)>" % ("api" if k == "decisoes" else k, len(b["jsonata"]))
    out = {"chave": ch, "nome": t["Nome"], "descricao": t.get("Descricao"), "papel": k, "fluxo": f}
    json.dump(out, open(os.path.join(RAIZ, "maestros", "publicado", "%s_%s.json" % (ch, nome_arq(t["Nome"]))), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("maestro", ch, t["Nome"])
for k, t in st["tables"].items():
    c = A.um("/TablesCMaestro", "%06d" % t["tid"])
    out = {"tid": t["tid"], "titulo": t["titulo"], "colunas": [{"campo": x["name"], "rotulo": x["label"], "descricao": x.get("description")} for x in c.get("TColunas") or []],
           "registros": len(A.rows(t["tid"]))}
    json.dump(out, open(os.path.join(RAIZ, "tables", "estrutura", "%02d_%s.json" % (t["tid"], nome_arq(t["titulo"]))), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("table", t["tid"], t["titulo"], out["registros"], "registros")
e = A.um("/EmbedMaestro", st["embed"]).get("TEmbedMaestro") or {}
e.pop("TokenMaestro", None)
json.dump(e, open(os.path.join(RAIZ, "embeds", "embed_%s.json" % st["embed"]), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for ch in (st.get("cron_auth"), st.get("cron_motor")):
    c = A.um("/CronMaestro", ch)
    t = c.get("TCronMaestro") or {}
    req = re.sub(r'(?is)("key"\s*:\s*"Authorization"\s*,\s*"value"\s*:\s*")[^"]+', r"\1***", t.get("Request") or "")
    req = re.sub(r'(?i)("(PublicKey|chave)"\s*:\s*")[^"]+', r"\1***", req)
    req = re.sub(r"https://[^\"]+", "<webhook do Maestro>", req)
    out = {"chave": ch, "nome": t.get("Nome"), "tipo": t.get("Tipo"), "request": req, "agenda": c.get("TCron")}
    json.dump(out, open(os.path.join(RAIZ, "crons", "%s_%s.json" % (ch, t.get("Nome"))), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("cron", ch, t.get("Nome"))
