# -*- coding: utf-8 -*-
"""R13 - verificacoes complementares (SOMENTE LEITURA / negativas seguras; nenhum valor sensivel e impresso)."""
import sys, re, json, base64, time, hmac, hashlib, ssl, urllib.request, urllib.error, os
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd

d, f, tok = dd.pull("8238")
by = {b["name"]: b for b in f["config"]}
C = {c["key"]: c["value"] for c in f["constants"]}
print("== comprimento dos segredos (nao imprime valores) ==")
for k in ("CST_NX_SECRET", "CST_SESSION_SECRET", "CST_NX_MASTERS"):
    v = C.get(k, "")
    print("  %-20s len=%d" % (k, len(v)))
print("  CST_SESSION_TTL =", C.get("CST_SESSION_TTL"))

# 1) 8238 PARSE_App: cada 'caso' verifica o contexto assinado?
pa = by["PARSE_App"]["jsonata"]
casos = re.findall(r'if caso == "(\w+)": return (\w+)\(\)', pa)
print("\n== 8238 PARSE_App: casos e verificacao de contexto ==")
for caso, fn in casos:
    m = re.search(r"\n    def %s\(\):(.*?)(?=\n    def |\n    caso = )" % fn, pa, re.S)
    corpo = m.group(1) if m else ""
    print("  %-22s -> %-22s verify_context=%s  (corpo %d bytes)" % (caso, fn, "verify_context" in corpo, len(corpo)))

# 2) 8474 portal: validacao do token e expiracao
d4, f4, _ = dd.pull("8474")
b4 = {b["name"]: b for b in f4["config"]}
for nome in ("PARSE_Carregar", "PARSE_Enviar", "PARSE_Portal_Proposta"):
    code = b4.get(nome, {}).get("jsonata", "")
    toks = [ln.strip()[:170] for ln in code.split("\n") if re.search(r"token|Campo35|expir|Campo37", ln, re.I)]
    print("\n== 8474 %s (%d bytes): linhas sobre token/expiracao ==" % (nome, len(code)))
    for t in toks[:12]:
        print("   ", t)

# 3) 8495 EmailEntrada: valida remetente?
d5, f5, _ = dd.pull("8495")
b5 = {b["name"]: b for b in f5["config"]}
code = b5["PARSE_EmailEntrada"]["jsonata"]
print("\n== 8495 EmailEntrada: validacao ==")
for ln in code.split("\n"):
    if re.search(r"from|remet|dkim|spf|secret|token", ln, re.I):
        print("   ", ln.strip()[:170])
