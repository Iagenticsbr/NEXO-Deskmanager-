import json, subprocess, sys
from nx_ctx import call, sign
M = "ronaldo.bueno@iagentics.com.br"; R = "rodrigo.costa@iagentics.com.br"
cm = sign(M, "Ronaldo Bueno")
def nx(op):
    out = subprocess.run([sys.executable, "-X", "utf8", "t_buildnx.py", op], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    return out
print("ANTES     :", nx("6"))
print("liberar   :", call({"acao": "SalvarPerfil", "email": R, "nome": "Rodrigo da Costa", "chave_operador": "6", "perfis": ["gestor", "comprador"], "alias": "Rodrigo", "ctx": cm}))
print("DEPOIS    :", nx("6"))
cr = sign(R, "Rodrigo da Costa")
print("gestor lista pendencias (ctx Rodrigo, tentando se passar por 'ronaldo'):", str(call({"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": "ronaldo", "ctx": cr}))[:160])
print("gestor tentando admin (SalvarPerfil):", call({"acao": "SalvarPerfil", "email": R, "perfis": ["master"], "ctx": cr}))
print("revogar   :", call({"acao": "SalvarPerfil", "email": R, "perfis": [], "ativo": "N", "ctx": cm}))
print("REVOGADO  :", nx("6"))
