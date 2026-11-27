"""IAG-34 - criar tabela Nexo_Aprovacao_Indicada (controle da etapa do
aprovador indicado: 1 linha por RC/pacote). Como QUALQUER tabela nova
criada nesta sessao fica com /lista bloqueado (confirmado -- rate-limit ou
cota da plataforma, documentado no INCIDENTE-000004.md), o design desta
tabela e feito desde o INICIO para funcionar 100% via ROTA SINGULAR
(POST/PUT direto por Chave), sem nunca depender de /lista:

- Para "listar pendencias do aprovador", em vez de /TablesMaestro40/lista
  (bloqueada), o backend vai escanear as RCs reais (Table 1, que funciona
  normalmente) e para cada RC com Campo50 vazio (nunca decidida nesta
  etapa) verificar se existe uma linha de controle correspondente via
  rota singular por chave sequencial -- mas isso exigiria um indice.

Decisao de design revisada (mais simples e robusta): a ETAPA do aprovador
indicado NAO precisa de tabela propria. Ela e controlada por 2 campos NOVOS
na propria linha da RC (Table 1), gravados pelo PARSE_App no momento da
criacao: status intermediario dedicado + o nome do aprovador indicado
preservado de forma ESTAVEL (sem ser sobrescrito pela alcada depois, ao
contrario de Campo42/Campo50 que SAO sobrescritos).

Por isso a IAG-34 usa 1 coluna nova na Table 1 (Campo57 = "AprovadorIndicadoEstavel",
preenchida uma unica vez na criacao, nunca mais tocada) + reaproveita o status
existente (Campo33) com um valor novo "Aguardando Aprovador Indicado" --
SEM precisar de tabela nova. Decisao tomada apos confirmar que criar tabela
nova esta bloqueado nesta sessao (ver INCIDENTE-000004.md) -- evita repetir
o mesmo problema.

A delegacao (gestor delega aprovacao a outra pessoa) e registrada em JSON
dentro da MESMA linha da RC, campo novo Campo58 (nao confundir com o Campo58
da Table 5, tabelas diferentes).

Uso: python _iag34_p1_add_colunas_rc.py [--apply]
"""
import json, urllib.parse, datetime, os, sys
from _dm_conn import login, _req, HOST_API

APPLY = "--apply" in sys.argv
t = login()

def get_schema(chave):
    body = "Chave=%s&OrigemID=&App=Panel" % str(chave).zfill(6)
    return json.loads(_req(HOST_API + "/TablesCMaestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"},
        method="POST"))

j = get_schema(1)
cols = j.get("TColunas", [])
tt = j.get("TTableCMaestro", {})
perms = j.get("TPerms", [])
print("Titulo=%s colunas=%d" % (tt.get("Titulo"), len(cols)))

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-34-SCHEMA1-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
json.dump(j, open(os.path.join(bkdir, "schema-000001.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("BACKUP", os.path.join(bkdir, "schema-000001.json"))

nomes = [c.get("name") for c in cols]
novas = []
if "Campo57" not in nomes:
    novas.append({"name": "Campo57", "type": "text", "label": "AprovadorIndicadoEstavel",
        "description": "Nome do aprovador indicado na abertura (nunca sobrescrito depois, IAG-34)",
        "grid": "N", "import": "S", "export": "S", "required": "N", "Ex": "0"})
if "Campo58" not in nomes:
    novas.append({"name": "Campo58", "type": "text", "label": "DelegacaoAprovadorIndicado",
        "description": "JSON {delegado_para, delegado_por, data} quando o aprovador indicado delega a decisao (IAG-34)",
        "grid": "N", "import": "S", "export": "S", "required": "N", "Ex": "0"})

if not novas:
    print("Campo57 e Campo58 JA existem -- nada a fazer.")
    raise SystemExit(0)

novas_cols = cols + novas
print("Vai adicionar %d coluna(s) nova(s): %s" % (len(novas), [n["label"] for n in novas]))

dados = {"TTableCMaestro": tt, "TPerms": perms, "TColunas": novas_cols}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"

if not APPLY:
    print("DRY-RUN: schema montado com %d colunas (%d+%d). Rode com --apply." % (len(novas_cols), len(cols), len(novas)))
    raise SystemExit(0)

out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT resp:", out[:200])

j2 = get_schema(1)
nomes2 = [c.get("name") for c in j2.get("TColunas", [])]
print("VERIFICACAO: colunas=%d Campo57_presente=%s Campo58_presente=%s" % (len(nomes2), "Campo57" in nomes2, "Campo58" in nomes2))
