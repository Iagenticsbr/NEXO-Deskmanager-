# -*- coding: utf-8 -*-
"""R13 - Auditoria estatica de acessos (SOMENTE LEITURA): para cada Maestro, lista cada acao, o nivel de guard exigido,
se grava dados / envia e-mail, e sinaliza gravacao sem guard. Saida: r13_matriz_acoes.json / .md"""
import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd

MAESTROS = ["8162", "8195", "8238", "8276", "8197", "8653", "8657", "8704", "8784", "8451", "8474", "8495", "8557", "8684"]
RX_NIVEL = re.compile(r"_nx_guard\(memoria,\s*['\"](\w+)['\"]\)")
WRITE_PAT = [r"requests\.put\(", r"requests\.delete\(", r"\b_put\(", r"\b_del\(", r'api_request\(\s*["\']PUT', r'api_request\(\s*["\']DELETE', r'method\s*=\s*["\']PUT', r"TablesMaestro\d+\"?,\s*headers=H,\s*json=\{\"TTableMaestro", r"requests\.post\(\"https://api\.desk\.ms/TablesMaestro\d+\"(?!/)"]
RX_WRITE = re.compile("|".join(WRITE_PAT))
RX_MAIL = re.compile(r"smtp|HTTP_Email|HTTP_Enviar|sendmail|enviar_email", re.I)
rows = []
resumo = {}
for ch in MAESTROS:
    try:
        d, f, t = dd.pull(ch)
    except Exception as e:
        resumo[ch] = "ERRO ao ler: %s" % str(e)[:80]
        continue
    nome = d["TMaestro"].get("Nome") or d["TMaestro"].get("Descricao") or ""
    by = {b["name"]: b for b in f["config"]}
    acoes = []
    for b in f["config"]:
        if b["name"].startswith("CASE_"):
            acoes.append(b["name"][5:])
    resumo[ch] = {"nome": nome, "blocos": len(f["config"]), "acoes": len(acoes)}
    # acoes por bloco CASE_/PARSE_
    for a in acoes:
        pb = by.get("PARSE_" + a)
        code = (pb or {}).get("jsonata", "") if pb else ""
        nivel = None
        m = RX_NIVEL.search(code)
        if m:
            nivel = m.group(1)
        elif "_guard()" in code and "nx_masters" in code:
            nivel = "master(8704)"
        elif "nx_masters" in code or "hmac" in code.lower():
            nivel = "hmac(outro)"
        ctx = "ctx" in code
        w = bool(RX_WRITE.search(code))
        mail = bool(RX_MAIL.search(code)) or bool(by.get("HTTP_Email_" + a))
        rows.append({"maestro": ch, "acao": a, "nivel": nivel or "-", "grava": w, "email": mail, "usa_ctx": ctx, "bytes": len(code), "tem_parse": bool(pb)})
    # blocos PARSE sem CASE (ex.: Page_Html, Authorization) tratados a parte
    extra = [b["name"] for b in f["config"] if b["name"].startswith("PARSE_") and b["name"][6:] not in acoes]
    resumo[ch]["parse_sem_case"] = extra
json.dump({"resumo": resumo, "acoes": rows}, open("r13_matriz_acoes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("== resumo por Maestro ==")
for ch, r in resumo.items():
    print(ch, r if isinstance(r, str) else {k: (v if k != "parse_sem_case" else v[:8]) for k, v in r.items()})
print("\n== acoes por maestro e nivel ==")
for ch in MAESTROS:
    rs = [r for r in rows if r["maestro"] == ch]
    if not rs:
        continue
    cont = {}
    for r in rs:
        cont[r["nivel"]] = cont.get(r["nivel"], 0) + 1
    print(ch, len(rs), "acoes | niveis:", cont)
print("\n== ACOES QUE GRAVAM/ENVIAM SEM GUARD (nivel '-') ==")
for r in rows:
    if r["nivel"] == "-" and (r["grava"] or r["email"]):
        print("  %s.%s  grava=%s email=%s usa_ctx=%s" % (r["maestro"], r["acao"], r["grava"], r["email"], r["usa_ctx"]))
print("\n== ACOES SEM GUARD (todas, leitura) ==")
for r in rows:
    if r["nivel"] == "-" and not (r["grava"] or r["email"]):
        print("  %s.%s usa_ctx=%s" % (r["maestro"], r["acao"], r["usa_ctx"]))
