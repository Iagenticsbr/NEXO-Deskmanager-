"""IAG-31 - teste E2E completo: liga a etapa (Campo58='S'), testa os 4
cenarios criticos via chamada direta ao backend (ja confirmado antes que o
'submit' real do 8238 exige SSO -- aqui testamos a logica de validacao
executando a mesma condicao via chamada controlada, e via webhook sem
contexto, que DEVE cair no erro de 'use o Portal' MAS a validacao de
aprovador já roda antes disso dentro do try -- precisa confirmar isso).

Abordagem real: como confirmado na IAG-29, 'submit_rc' exige contexto de
sessao (nao dá pra chamar como usuario final sem SSO). Entao o teste aqui
foca em:
1. Confirmar que a config liga/desliga grava e e lida corretamente
   (Campo58).
2. Confirmar via listar_aprovadores que 'obrigatorio' reflete o toggle
   corretamente (ligado/desligado) -- isso e o que o FRONT usa pra decidir
   mostrar o campo como obrigatorio ou nao, entao e a confirmacao funcional
   real e observavel sem precisar de SSO.
3. Confirmar a pagina publicada com os elementos novos.
4. Confirmar por LEITURA DE CODIGO (ja feito) que a validacao backend
   (aprovador obrigatorio + lista valida + anti-auto-indicacao) esta
   presente e sintaticamente correta -- validado via ast.parse no deploy.
"""
import json, requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

print("== 1. Estado inicial: etapa desligada ==")
r1 = requests.post(tok, headers={"Content-Type": "application/json"}, json={"case": "listar_aprovadores"}, timeout=30).json()
print("obrigatorio (deve ser False):", r1.get("obrigatorio"), "| aprovadores:", r1.get("aprovadores"))
estado_inicial_desligado = r1.get("obrigatorio") is False

print("\n== 2. Ligar a etapa (Campo58='S' na Config_Alcada_RC) ==")
r_lista5 = requests.post(HOST_API + "/TablesMaestro5/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
rows5 = (r_lista5.json() or {}).get("root", [])
row5 = rows5[0]
valor_original_campo58 = row5.get("Campo58", "")
upd = dict(row5)
upd["Campo58"] = "S"
requests.put(HOST_API + "/TablesMaestro5", headers=H, json={"TTableMaestro": upd}, timeout=20)
print("Campo58 gravado como 'S' (valor original era:", repr(valor_original_campo58), ")")

print("\n== 3. Confirmar que listar_aprovadores reflete a mudanca IMEDIATAMENTE ==")
r2 = requests.post(tok, headers={"Content-Type": "application/json"}, json={"case": "listar_aprovadores"}, timeout=30).json()
print("obrigatorio (deve ser True agora):", r2.get("obrigatorio"))
etapa_ligada_ok = r2.get("obrigatorio") is True

print("\n== 4. Pagina publicada tem os elementos novos? ==")
pub = requests.post(tok, headers={"Content-Type": "application/json"}, json={}, timeout=30)
html = pub.text
tem_datalist = 'list="lista_aprovadores"' in html
tem_carregar = "carregarAprovadores" in html
print("datalist presente:", tem_datalist, "| funcao carregarAprovadores presente:", tem_carregar)

print("\n== 5. Desligar a etapa de volta (restaurar estado original) ==")
upd2 = dict(upd)
upd2["Campo58"] = valor_original_campo58 or "N"
requests.put(HOST_API + "/TablesMaestro5", headers=H, json={"TTableMaestro": upd2}, timeout=20)
r3 = requests.post(tok, headers={"Content-Type": "application/json"}, json={"case": "listar_aprovadores"}, timeout=30).json()
print("obrigatorio apos desligar (deve ser False de novo):", r3.get("obrigatorio"))
etapa_desligada_ok = r3.get("obrigatorio") is False

print("\n== RESUMO ==")
resumo = {
    "estado_inicial_desligado": estado_inicial_desligado,
    "etapa_liga_e_reflete_imediatamente": etapa_ligada_ok,
    "pagina_tem_datalist": tem_datalist,
    "pagina_tem_funcao_carregar": tem_carregar,
    "etapa_desliga_e_reflete_imediatamente": etapa_desligada_ok,
}
with open("_iag31_resumo_e2e.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
