# -*- coding: utf-8 -*-
"""R23 (SO LEITURA): extrai da casca servida (hmg x iagentics) o formulario de RC (data-b64) e o NX (perfis/frames)."""
import sys, json, re, base64, html as H
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import requests
from r23_env import Amb
import dm_deploy as dd
def casca(url, pref, op):
    t = requests.post(url, json={"prefixo": pref, "operador_cod": op, "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=120).text
    b64 = re.findall(r'data-b64="([^"]*)"', t)
    nx = re.findall(r"NX_B64\s*=\s*['\"]([^'\"]*)['\"]|var NX\s*=\s*([^;]{0,300})", t)
    print("== %s op %s: %d bytes | data-b64: %s" % (pref, op, len(t), [len(x) for x in b64]))
    for m in re.finditer(r"nx_b64|NX=|var NX", t):
        print("   ctx NX:", t[m.start():m.start() + 160].replace("\n", " ")); break
    if b64 and b64[0]:
        form = base64.b64decode(b64[0]).decode("utf-8", "replace")
        print("   form: %d bytes | title: %s" % (len(form), re.findall(r"<title>(.*?)</title>", form)[:1]))
        for kw in ("erro", "Erro", "não foi", "Nao foi", "indispon", "Sessão", "sessao"):
            for m in list(re.finditer(kw, form))[:2]:
                print("   [%s]" % kw, re.sub(r"\s+", " ", form[max(0, m.start() - 120):m.start() + 160]))
    return t
A = Amb("hmg"); A.login()
d, f = A.pull("8533")
th = casca(d["TMaestro"]["Token"], A.prefixo, "4")
d2, f2, _ = dd.pull("8238")
ti = casca(d2["TMaestro"]["Token"], "iagentics", "4")
open("r23_casca_hmg.html", "w", encoding="utf-8").write(th)
open("r23_casca_iag.html", "w", encoding="utf-8").write(ti)
ops = A.post("/Operadores/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false")
print("operadores hmg:", [(o.get("Chave"), (o.get("Nome") or "")[:20]) for o in (ops.get("root") or [])][:10])
