from nx_ctx import call, sign
M = "ronaldo.bueno@iagentics.com.br"
print(call({"acao": "SalvarPerfil", "email": M, "nome": "Ronaldo Bueno", "chave_operador": "4", "perfis": ["master", "comprador", "gestor"], "alias": "ronaldo", "por": "Ronaldo Bueno", "ctx": sign(M, "Ronaldo Bueno")}))
print(str(call({"acao": "ListarPerfis", "ctx": sign(M)}))[:400])
