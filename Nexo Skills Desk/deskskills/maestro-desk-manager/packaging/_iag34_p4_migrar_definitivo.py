"""IAG-34 - MIGRACAO DEFINITIVA: cria tabela nova 'Nexo_Compradores_Config_v2'
com o schema COMPLETO desde o inicio (10 colunas: as 7 originais da Central
de Compradores + as 3 novas da IAG-34), SEM editar schema depois (unica
operacao que confirmamos causar bloqueio nesta sessao -- criar do zero
funciona, editar depois nao).

Migra a linha de config da IAG-31 (__CONFIG_APROVADOR_OBRIGATORIO__,
Chave 1365 na tabela 28 bloqueada) para a tabela nova.

Depois disso, TODOS os Maestros que leem/gravam TablesMaestro28
(008784/Central de Compradores, 8195/PARSE_Listar+PARSE_Dossie, 8238/
PARSE_App) precisam ser repontados para a tabela nova.

Uso: python _iag34_p4_migrar_definitivo.py [--apply]
"""
import json, urllib.parse, time, sys
from _dm_conn import login, _req, HOST_API
import requests

APPLY = "--apply" in sys.argv
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

labels_originais = [
    ("ChaveOperador", "Chave do Operador no Desk Manager"),
    ("NomeComprador", "Nome do comprador (cache)"),
    ("EmailComprador", "E-mail do comprador (cache)"),
    ("Categorias", "JSON: lista de categorias atendidas, com flag de padrao"),
    ("Times", "JSON: lista de times (Grupos) atendidos"),
    ("Ativo", "S ou N"),
    ("AtualizadoEm", "Data/hora da ultima atualizacao (texto)"),
]
labels_novos = [
    ("TipoLinha", "'comprador' (IAG-38) ou 'aprovacao_rc' (IAG-34) ou 'config' (IAG-31) -- discrimina o uso da linha"),
    ("PacoteRC", "Codigo do pacote da RC (chave logica da linha de aprovacao, IAG-34)"),
    ("DadosAprovacaoRC", "JSON com os dados da etapa de aprovador indicado (IAG-34)"),
]

cols = [{"name": "", "type": "text", "label": lb, "description": ds, "grid": "N" if lb not in ("ChaveOperador","NomeComprador","EmailComprador","Ativo","AtualizadoEm") else "S",
         "import": "S", "export": "S", "required": "N", "Ex": "0"} for lb, ds in labels_originais + labels_novos]
print("Total colunas:", len(cols))

if not APPLY:
    print("DRY-RUN: schema montado com %d colunas. Rode com --apply." % len(cols))
    raise SystemExit(0)

dados = {
    "TTableCMaestro": {"Chave": "", "Titulo": "Nexo_Compradores_Config_v2", "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": cols,
}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("Criada:", out)
chave = out.strip().strip('"')

tid_r = requests.post(HOST_API + "/TablesCMaestro", headers=H, json={"Chave": chave}, timeout=20)
tid = tid_r.json().get("TTableCMaestro", {}).get("ID")
print("ID real:", tid, "| aguardando 15s para propagacao...")
time.sleep(15)

# migrar a linha de config da IAG-31
r_old = requests.post(HOST_API + "/TablesMaestro28", headers=H, json={"Chave": 1365}, timeout=20)
row_old = r_old.json().get("TTableMaestro", {})
print("Linha antiga lida:", row_old.get("Campo26"))

novo = {"Chave": "", "Campo26": row_old.get("Campo26", ""), "Campo27": row_old.get("Campo27", ""),
        "Campo28": row_old.get("Campo28", ""), "Campo29": row_old.get("Campo29", "[]"),
        "Campo30": row_old.get("Campo30", "[]"), "Campo31": row_old.get("Campo31", "N"),
        "Campo32": row_old.get("Campo32", ""), "Campo33": "config"}
r_new = requests.put(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": novo}, timeout=20)
print("PUT migracao:", r_new.status_code, r_new.text[:200])

time.sleep(2)
r_test = requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
print("Teste de acesso /lista na tabela nova:", r_test.status_code, r_test.text[:300])

with open("_iag34_migracao_definitiva.json", "w", encoding="utf-8") as f:
    json.dump({"chave": chave, "id": tid, "lista_funciona": "erro" not in r_test.text}, f, indent=2, ensure_ascii=False)
