"""IAG-38 - Parte 1: criar a tabela nova Nexo_Compradores_Config e o
Maestro novo 'Nexo - Central de Compradores' (Central de controle:
comprador <-> categoria e time).

Decisao de design (documentada tambem no memory.md):
- "Comprador" = Operador do Desk (API /Operadores/lista) -- reaproveita
  cadastro nativo, sem duplicar usuarios.
- "Time" = Grupo do Desk (API /Grupos/lista, campo GrupoPrincipal do
  Operador) -- reaproveita estrutura nativa de grupos de atendimento.
- "Categoria" continua sendo texto livre (mesmo padrao ja usado na RC/RFQ,
  sem tabela propria de categorias no sistema).
- Vinculo N:N comprador<->categoria e comprador<->time gravado em UMA LINHA
  POR COMPRADOR na tabela nova (mais simples de listar "o que cada
  comprador atende" de uma vez, que e o 1o Pronto-quando da spec).
  Schema da tabela Nexo_Compradores_Config:
    Campo26 = chave_operador (Chave do Operador no Desk)
    Campo27 = nome_comprador (cache do nome, pra nao precisar rechamar a API toda hora)
    Campo28 = email_comprador (cache do email)
    Campo29 = categorias (JSON: [{categoria, padrao:bool}])
    Campo30 = times (JSON: array de nomes de Grupo)
    Campo31 = ativo (S/N)
    Campo32 = atualizado_em

Nova Table (chave nova, criada via API de criacao de tabela -- operacao
segura, mesmo padrao ja usado para a Nexo_RFQ_SetupTemplates na IAG-172,
nunca editar schema de tabela existente).

Novo Maestro 'Nexo - Central de Compradores', com acoes:
  ListarCompradoresConfig -> le a tabela nova + enriquece com Operadores
    reais (nome/email atualizados, nao so o cache) + lista de categorias
    distintas ja usadas em RC/RFQ (para popular um seletor) + lista de
    Grupos (times) reais do Desk.
  SalvarComprador -> upsert (por chave_operador) do vinculo de um comprador
    (categorias + times + comprador padrao por categoria).
  ListarOperadoresDisponiveis -> /Operadores/lista (para o seletor "add
    comprador").

Uso:
  python _iag38_p1_criar_infra.py            -> dry-run (nao grava)
  python _iag38_p1_criar_infra.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_post, raw_put, HOST_API, HOST_ENV

APPLY = "--apply" in sys.argv

log = []
def L(m):
    log.append(m)
    print(m)

token = login()

# ---------------------------------------------------------------------------
# PASSO 1: criar a tabela nova (operacao segura, nao-destrutiva)
# ---------------------------------------------------------------------------
L("== PASSO 1: criar tabela Nexo_Compradores_Config ==")
if APPLY:
    schema = {
        "TTable": {
            "Nome": "Nexo_Compradores_Config",
            "Campos": [
                {"Nome": "chave_operador", "Tipo": "Texto"},
                {"Nome": "nome_comprador", "Tipo": "Texto"},
                {"Nome": "email_comprador", "Tipo": "Texto"},
                {"Nome": "categorias", "Tipo": "TextoGrande"},
                {"Nome": "times", "Tipo": "TextoGrande"},
                {"Nome": "ativo", "Tipo": "Texto"},
                {"Nome": "atualizado_em", "Tipo": "Texto"},
            ]
        }
    }
    L("Tentando criar via /Tables (schema pode variar -- ver resposta)")
    try:
        r = raw_post(token, "/Tables", json.dumps(schema), host=HOST_API)
        L("Resposta criacao de tabela: %s" % r[:300])
    except Exception as e:
        L("AVISO: criacao automatica de tabela falhou (%s) -- caira no fallback manual abaixo" % str(e)[:200])
else:
    L("DRY-RUN: pulando criacao real da tabela (sera feita so com --apply)")
