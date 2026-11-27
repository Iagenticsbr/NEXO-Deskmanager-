# -*- coding: utf-8 -*-
"""R17 diag IA (leitura): a IA devolve null por que? testa variantes."""
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
by = {b["name"]: b for b in f["config"]}
src = by["PARSE_Sugerir_Fornecedores"]["jsonata"]
g = {}
exec(src[src.index("prompt_system = ("):src.index("prompt_user = ")], g)
SYS = g["prompt_system"]


def ia(system, user, tag):
    t0 = time.time()
    r = requests.post(URL, headers=H, json={"system": system, "user": user}, timeout=120)
    print("[%s] HTTP %s %.1fs len(system)=%d len(user)=%d -> %s" % (tag, r.status_code, time.time() - t0, len(system), len(user), r.text[:220].replace("\n", " ")))
    return r


ia("Responda apenas JSON.", '{"pergunta":"diga ola"}', "trivial")
cands = [{"chave": 1, "nome": "Sistemas Prime S.A.", "email": "x@x.com", "observacoes": "Categoria: TI e Tecnologia"}, {"chave": 2, "nome": "Gomes Papeis & Cia", "email": "y@x.com", "observacoes": "Categoria: Administrativo e Escritorio"}]
u = json.dumps({"item": "Notebook corporativo", "categoria": "", "quantidade": "10", "valor_estimado": "5000", "fornecedores_homologados_cadastrados": cands}, ensure_ascii=False)
ia(SYS, u, "prompt original, 2 candidatos")
ia(SYS.replace("\\\"", "'"), u, "prompt original sem aspas escapadas")
SYS2 = ("Voce e um assistente de sourcing. Dado um item e uma lista de fornecedores, retorne ate 3 fornecedores da lista que atendem ao item e 1 de mercado. "
        'Responda SOMENTE JSON: {"sugestoes":[{"tipo":"homologado|mercado","chave_cliente":null,"nome":"","email":null,"motivo":""}]}')
ia(SYS2, u, "prompt curto")
cands15 = [{"chave": 1000 + i, "nome": "Fornecedor %d Ltda" % i, "email": "f%d@x.com" % i, "observacoes": "Categoria: TI e Tecnologia"} for i in range(15)]
u15 = json.dumps({"item": "Notebook", "categoria": "", "quantidade": "10", "valor_estimado": "5000", "fornecedores_homologados_cadastrados": cands15}, ensure_ascii=False)
ia(SYS2, u15, "prompt curto, 15 candidatos")
r = ia(SYS, u15, "prompt original, 15 candidatos")
