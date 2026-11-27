# -*- coding: utf-8 -*-
"""S2: checagens locais de montagem (nao acessa o Desk): compila Python, node --check, cp1252, sem '{{', mascaramento."""
import os, sys, re, json, base64, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import s2_build as sb
import r28_deploy as r28
F = []
def ok(c, t):
    print(("OK  " if c else "FALHA ") + t)
    if not c: F.append(t)

sup = sb.suporte("s" * 64, "4", 43, 99, "https://exemplo/?token=x.1.y", {"bug": "1", "duvida": "2", "configuracao": "3", "acesso": "4", "melhoria": "5"}); ok(True, "suporte compila (%d bytes)" % len(sup))
ag = sb.agente("iagentics", "a" * 64, "https://exemplo/?token=x.2.y", "8238"); ok(True, "agente v1.3 compila (%d bytes)" % len(ag))
co = sb.corretor("iagentics", "c" * 64); ok(True, "corretor compila (%d bytes)" % len(co))
for prefixo in ("iagentics_8238", "iagenticshmg_8533"):
    antes = open(os.path.join(AQUI, "s1_live", prefixo + "_PARSE_External_MiniApp.txt"), encoding="utf-8").read()
    h = sb.casca(antes, "https://exemplo/?token=x.3.y")
    n = r28.dd.node_check(h.replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "s2casca")
    ok('id="bsup"' in h and "supInit();" in h, "casca %s: botao + init (%d scripts no node --check, %d -> %d bytes)" % (prefixo, n, len(antes), len(h)))
page = open(os.path.join(AQUI, "r20_migrador_page.html"), encoding="utf-8").read()
tpl = r28.js_ascii(page.replace("__SELF_URL__", "https://x").replace("__PREFIXO_ORIGEM__", "Iagentics").replace("__SUP_URL__", "https://y"))
p2 = tpl.replace("__TICKET__", "")
sb.checar(p2, "pagina")
n = r28.dd.node_check(p2, "s2mgr"); ok('id="aba_tkt"' in p2, "pagina do Manager: aba Tickets, %d scripts no node --check, %d bytes" % (n, len(p2)))
ok(not re.search(r"__(SELF|PREFIXO|SEGREDO|OPERADORES|MGR_TID|SUP_URL)__", p2), "pagina sem placeholders")

# mascaramento: reversivel, determinista, esconde segredos
g = {"Falha": Exception, "re": re, "hashlib": hashlib, "ast": __import__("ast")}
exec("def _x():\n pass\n" + "\n".join(l[1:] if l.startswith(" ") else l for l in sb.comum().split("\n")), g)
cod = 'x = "b6be269fe514be62d8a5ffeb8594ac4f90a024d6bcece814ca7ab52a3bea69de"\nu = "https://a.lambda/?token=iagentics.8195.AbCdEf123456789&get=true"\ny = "%s"\nz = "b6be269fe514be62d8a5ffeb8594ac4f90a024d6bcece814ca7ab52a3bea69de"\n' % base64.b64encode(b"x" * 90).decode()
m, mapa = g["mascarar"](cod)
ok("b6be269f" not in m and "AbCdEf" not in m and "eHh4" not in m and any(m.count(k) == 2 for k in mapa), "mascaramento esconde hex, token e base64; mesmo segredo = mesmo marcador (%d marcadores)" % len(mapa))
ok(g["desmascarar"](m, mapa) == cod and g["mascarar"](cod)[0] == m, "mascaramento reversivel e determinista")
e = [{"buscar": 'y = "', "trocar": 'y2 = "'}]
n2 = g["editar"](m, e); ok(g["editar"](n2, e, True) == m, "edicao e desfazer exatos")
try:
    g["validar"](m, m.replace("x = ", "x = exec("), "jsonata", mapa); ok(False, "validar deveria recusar exec(")
except Exception as ex:
    ok("proibidas" in str(ex), "validar recusa exec( novo")
try:
    g["validar"]("#python\nx=1\n", "#python\nx=(\n", "python", {}); ok(False, "validar deveria recusar sintaxe")
except Exception as ex:
    ok("compila" in str(ex), "validar recusa Python que nao compila")
try:
    g["validar"]("a", "a" + "{" * 2, "jsonata", {}); ok(False, "validar deveria recusar chaves duplas")
except Exception as ex:
    ok("chaves duplas" in str(ex), "validar recusa chaves duplas novas")
try:
    g["validar"]("a", "a __S9__", "jsonata", {}); ok(False, "marcador inexistente")
except Exception as ex:
    ok("inexistentes" in str(ex), "validar recusa marcador de segredo inventado")
print("\n%d falha(s)" % len(F)); sys.exit(1 if F else 0)
