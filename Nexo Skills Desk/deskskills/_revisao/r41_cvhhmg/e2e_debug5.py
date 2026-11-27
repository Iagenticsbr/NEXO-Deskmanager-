# -*- coding: utf-8 -*-
"""(1) Registra o master atual (CST_NX_MASTERS) como PERFIL master no cvhhmg (Nexo exige >=1 master na tabela de acessos).
(2) Le no 98275 como o convite recebe a descricao do fornecedor."""
import sys, os, json, re, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from e2e_cvhhmg_ctx import E, ctx, TOKEN, C
ADM = ctx["FRAMES"]["adm"]; mctx = E._sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")
r = E._post(ADM, {"acao": "SalvarPerfil", "email": ctx["MASTER"], "nome": "Ronaldo Bueno", "chave_operador": "191", "perfis": ["master"], "ctx": mctx})
print("SalvarPerfil master ->", r)
time.sleep(2)
print("ListarPerfis ->", E._post(ADM, {"acao": "ListarPerfis", "ctx": mctx}).get("perfis_json", "")[:400])
d, f = C.pull(98275)
s = json.dumps(f, ensure_ascii=False).replace('\\"', '"').replace("\\n", "\n")
for m in re.finditer(r"descricao_obrigatoria", s):
    print("CTX:", s[max(0, m.start() - 900):m.start() + 80]); print("-----"); break
print("campos b.get:", sorted(set(re.findall(r'(?:b|body|p|dados)\.get\("(\w+)"', s)))[:80])
