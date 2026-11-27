# -*- coding: utf-8 -*-
"""S1: sonda (SO LEITURA) a estrutura de chamados nativos no ambiente. Nao imprime segredos."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics"); tk = A.login()
def api(caminho, corpo):
    r = requests.post("https://api.desk.ms" + caminho, headers={"Authorization": tk, "Content-Type": "application/json"}, json=corpo, timeout=60)
    try:
        return r.json()
    except Exception:
        return {"_raw": r.text[:300], "_status": r.status_code}
def mostra(nome, j, campos=None, n=40):
    rows = j.get("root") if isinstance(j, dict) else None
    print("\n==", nome, "total=", (j or {}).get("total") if isinstance(j, dict) else "?", "| erro=", (j or {}).get("erro") if isinstance(j, dict) else j)
    for x in (rows or [])[:n]:
        print("  ", {k: x.get(k) for k in (campos or list(x.keys())[:8])})
    if rows is None:
        print("  ", str(j)[:400])
lst = {"Pesquisa": "", "Ativo": "1", "Ordem": [{"Coluna": "Nome", "Direcao": "true"}]}
mostra("Status", api("/Status/lista", lst))
mostra("Grupos", api("/Grupos/lista", lst))
mostra("Operadores", api("/Operadores/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on", "Email": "on", "GrupoPrincipal": "on", "CodGrupo": "on"}, "Ordem": [{"Coluna": "Nome", "Direcao": "true"}]}))
mostra("FormaAtendimento", api("/FormaAtendimento/lista", lst))
mostra("Causas", api("/Causas/lista", lst), n=10)
mostra("Solicitacoes", api("/Solicitacoes/lista", lst), n=15)
mostra("TipoOcorrencia", api("/TipoOcorrencia/lista", lst), n=15)
mostra("Prioridades", api("/Prioridades/lista", lst), n=10)
mostra("AutoCategorias", api("/ChamadosSuporte/ListaAutocategoria", {"Pesquisa": ""}), n=15)
mostra("Clientes", api("/Clientes/lista", lst), ["Chave", "NomeFantasia", "RazaoSocial", "Nome"], n=10)
ch = api("/ChamadosSuporte/lista", {"Pesquisa": "", "Ativo": "Todos", "StatusSLA": "N", "Colunas": {"Chave": "on", "CodChamado": "on", "NomeStatus": "on", "Assunto": "on", "NomePrioridade": "on", "DataCriacao": "on", "NomeOperador": "on", "NomeGrupo": "on", "SolicitanteEmail": "on"}, "Ordem": [{"Coluna": "Chave", "Direcao": "false"}]})
mostra("Chamados", ch, n=12)
