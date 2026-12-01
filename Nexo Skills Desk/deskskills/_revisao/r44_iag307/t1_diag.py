# -*- coding: utf-8 -*-
"""Task 1c: confirma premissas no hmg (so leitura, nada gravado).
- ligacao RFQ (T26) -> RC (T1) -> e-mail do requisitante (T1 Campo51)
- propostas (T7) por RFQ/pacote
- T1 aceita anexo (files.desk.ms/v1/lista responde para registros da T1)
- estrutura das Tables 1, 7, 10, 21, 26 (campos e flag de anexo)
Saida: out/t1_diag.json + resumo no terminal (sem segredos)."""
import json, os, re, requests
from _env import Amb, OUT
A = Amb("hmg")
tok = A.login()
H = {"Authorization": tok, "Content-Type": "application/json"}


def rows(tid, q=""):
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=60)
    j = r.json() or {}
    return j.get("root") or [], j.get("total")


rel = {}
for tid in (1, 7, 10, 21, 26):
    est = A.um("/TablesCMaestro", tid)
    t = est.get("TTablesCMaestro") or est.get("root") or est
    info = {k: t.get(k) for k in ("Titulo", "Anexo", "Ativo") if isinstance(t, dict)}
    cols = []
    for c in (t.get("Colunas") or t.get("Campos") or []) if isinstance(t, dict) else []:
        if isinstance(c, dict):
            cols.append({k: c.get(k) for k in ("Campo", "Nome", "Titulo", "Tipo") if k in c})
    info["colunas"] = cols
    info["chaves_estrutura"] = list(t.keys())[:40] if isinstance(t, dict) else str(type(t))
    rel["T%d" % tid] = info
    print("T%d" % tid, {k: v for k, v in info.items() if k != "colunas" and k != "chaves_estrutura"}, "| colunas", len(cols))

t26, n26 = rows(26)
t1, n1 = rows(1)
t7, n7 = rows(7)
print("linhas: T26", len(t26), "/", n26, "| T1", len(t1), "/", n1, "| T7", len(t7), "/", n7)

rc_por_cod = {}
for r in t1:
    rc_por_cod.setdefault(str(r.get("Campo26", "")), []).append(r)


def pacote(rfq):
    m = re.match(r"^(RFQ-.+)-(\d{2})$", str(rfq or ""))
    return m.group(1) if m else str(rfq or "")


amostra = []
for q in sorted(t26, key=lambda x: int(x.get("Chave") or 0), reverse=True)[:25]:
    rfq = str(q.get("Campo27", ""))
    rc = str(q.get("Campo26", ""))
    linhas_rc = rc_por_cod.get(rc, [])
    emails = sorted(set(str(x.get("Campo51", "")).strip().lower() for x in linhas_rc))
    props = [p for p in t7 if str(p.get("Campo26")) in (rfq, pacote(rfq))]
    amostra.append({"chave": q.get("Chave"), "rfq": rfq, "rc": rc, "status": q.get("Campo33"), "requisitante_nome": q.get("Campo34"),
                    "categoria": q.get("Campo38"), "rc_linhas": len(linhas_rc), "rc_chaves": [x.get("Chave") for x in linhas_rc][:5],
                    "rc_emails": emails, "rc_pacotes": sorted(set(str(x.get("Campo52", "")) for x in linhas_rc)),
                    "propostas": len(props), "fornecedores": [p.get("Campo28") for p in props][:6]})
for a in amostra:
    print(a["chave"], a["rfq"], "| rc", a["rc"], "| status", a["status"], "| req", a["requisitante_nome"], "| emails", a["rc_emails"], "| props", a["propostas"])

# anexo na T1: testa a listagem (leitura) em 3 RCs
anexos_t1 = []
for r in t1[:3] + [x for x in t1 if x.get("Campo26") in [a["rc"] for a in amostra]][:3]:
    try:
        ra = requests.post("https://files.desk.ms/v1/lista", headers=H, json={"codtable": str(r.get("Chave")), "tables": "TablesMaestro1"}, timeout=30)
        j = ra.json() if ra.text.strip() else {}
        anexos_t1.append({"chave": r.get("Chave"), "http": ra.status_code, "qtd": len((j or {}).get("root") or []), "resp": str(j)[:160]})
    except Exception as e:
        anexos_t1.append({"chave": r.get("Chave"), "erro": str(e)[:160]})
print("files T1:", anexos_t1)

# eventos da T21 por tipo (so contagem)
t21, n21 = rows(21)
tipos = {}
for x in t21:
    tipos[str(x.get("Campo27", ""))] = tipos.get(str(x.get("Campo27", "")), 0) + 1
print("T21", len(t21), "/", n21, "tipos:", dict(sorted(tipos.items(), key=lambda kv: -kv[1])[:25]))
rel.update({"amostra_rfq": amostra, "anexos_t1": anexos_t1, "t21_tipos": tipos, "total_t21": [len(t21), n21],
            "total_t26": [len(t26), n26], "total_t1": [len(t1), n1], "total_t7": [len(t7), n7]})
json.dump(rel, open(os.path.join(OUT, "t1_diag.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("OK -> out/t1_diag.json")
