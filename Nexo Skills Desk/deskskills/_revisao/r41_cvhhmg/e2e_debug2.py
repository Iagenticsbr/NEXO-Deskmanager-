# -*- coding: utf-8 -*-
"""SO LEITURA: permissoes das tables (cvhhmg x iagentics), operador da chave de API e perfis existentes."""
import sys, json, base64, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
def tokinfo(tok):
    try:
        p = tok.split(".")[1]; p += "=" * (-len(p) % 4); return json.loads(base64.urlsafe_b64decode(p))
    except Exception as e:
        return {"nao_jwt": str(e)[:60], "len": len(tok)}
for nome, chave in (("iagentics", "000001"), ("cvhhmg", "000010")):
    A = Amb(nome); A.login()
    print("=====", nome, "token:", {k: v for k, v in tokinfo(A.tok).items() if k not in ("exp", "iat", "nbf")})
    t = A.um("/TablesCMaestro", chave)
    tt = t.get("TTableCMaestro") or {}
    print(" table", chave, {k: tt.get(k) for k in ("Titulo", "App", "Anexo", "Ativo", "Api", "AcessoApi", "PermApi")})
    print(" TPerms:", json.dumps(t.get("TPerms"), ensure_ascii=False)[:600])
    print(" outras chaves TTable:", sorted(tt.keys()))
    pf = A.post("/PerfilOperador/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false")
    print(" perfis:", [(x.get("Chave"), x.get("Nome") or x.get("Descricao")) for x in (pf.get("root") or [])][:30])
