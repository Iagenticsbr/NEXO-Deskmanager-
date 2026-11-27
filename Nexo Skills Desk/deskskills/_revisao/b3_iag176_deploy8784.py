"""Deploy IAG-176 no 8784: adiciona as 6 acoes (add_cases) e estende CadeiaAprovacaoRC com a etapa
'Aprovacao da selecao' da RFQ (le eventos APROVSEL:<pacote> da Table 21). So os blocos tocados mudam.
"""
import sys, json
from dm_deploy import pull, backup, put, bloco
import b3_iag176_backend as BK

APPLY = "--apply" in sys.argv

# Patch no CadeiaAprovacaoRC: injeta a etapa de aprovacao da selecao antes de montar o cadeia_json.
CAD_ANCHOR = '''  out["etapa_atual"] = atual
  out["valor_total"] = ("%.2f" % valor_total)
  out["cadeia_json"] = _j.dumps(cadeia, ensure_ascii=False)'''

CAD_INSERT = '''  # IAG-176: etapa 'Aprovacao da selecao' da RFQ (eventos APROVSEL:<pacote>)
  try:
   _rsel = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "APROVSEL:" + pacote, "Ativo": "1"}, timeout=30)
   _apsel = [x for x in ((_rsel.json() or {}).get("root") or []) if str(x.get("Campo26")) == ("APROVSEL:" + pacote)]
   _apsel.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   if _apsel:
    _ult = _apsel[-1]
    try:
     _ped = _j.loads(_ult.get("Campo31") or "{}")
    except Exception:
     _ped = {}
    _acao_sel = str(_ult.get("Campo27"))
    _st_sel = {"AprovacaoSelecaoSolicitada": "pendente", "SelecaoAprovada": "aprovado", "SelecaoReprovada": "reprovado"}.get(_acao_sel, "pendente")
    _quem_sel = _ped.get("aprovado_por") or _ped.get("aprovador") or ""
    cadeia.append({"etapa": "Aprovacao da selecao (RFQ)", "aprovador": _quem_sel or "(a definir)",
     "status": _st_sel, "quando": _ped.get("decidido_em", "") if _st_sel in ("aprovado", "reprovado") else "",
     "motivo": _ped.get("motivo", ""), "nota": ("total %.2f" % float(_ped.get("total") or 0)), "data_inicio": _ped.get("solicitado_em", "")})
  except Exception:
   pass
'''


d, fluxo, token = pull("8784")
names_before = {b["name"] for b in fluxo["config"]}

# 1) extend CadeiaAprovacaoRC
cad = bloco(fluxo, "PARSE_CadeiaAprovacaoRC")
assert CAD_ANCHOR in cad["jsonata"], "ancora CadeiaAprovacaoRC nao encontrada"
assert "APROVSEL:" not in cad["jsonata"], "CadeiaAprovacaoRC ja tem a etapa de selecao"
cad_new = cad["jsonata"].replace(CAD_ANCHOR, CAD_INSERT + CAD_ANCHOR, 1)
compile(cad_new.split("\n", 1)[1], "<Cadeia>", "exec")

# 2) add_cases (6 acoes)
BK.add_cases(fluxo)

# re-set the cadeia block (add_cases may have rebuilt config list order; find again)
bloco(fluxo, "PARSE_CadeiaAprovacaoRC")["jsonata"] = cad_new

names_after = {b["name"] for b in fluxo["config"]}
novos = sorted(names_after - names_before)
print("Novos blocos:", novos)
print("Total blocos:", len(fluxo["config"]), "| paths:", len(fluxo["tree"].split(";")))
print("CadeiaAprovacaoRC: +%d bytes" % (len(cad_new) - len(cad["jsonata"])))

# compile all new PARSE_ blocks
for acao, code, rm in BK.CASES:
    compile(bloco(fluxo, "PARSE_" + acao)["jsonata"].split("\n", 1)[1], "<%s>" % acao, "exec")
print("compile OK em todos os blocos novos.")

if not APPLY:
    print("DRY-RUN (use --apply). Nada gravado.")
    sys.exit(0)

backup("8784", d, "B3-8784-iag176")
n = put("8784", fluxo, token)
d2, f2, _ = pull("8784", token)
n2 = {b["name"] for b in f2["config"]}
for acao, code, rm in BK.CASES:
    assert ("PARSE_" + acao) in n2 and ("CASE_" + acao) in n2, "faltou %s" % acao
    assert bloco(f2, "PARSE_" + acao)["jsonata"] == bloco(fluxo, "PARSE_" + acao)["jsonata"], "jsonata divergiu %s" % acao
    tp = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao.CASE_%s.PARSE_%s" % (acao, acao)
    assert tp in f2["tree"], "tree sem %s" % tp
assert "APROVSEL:" in bloco(f2, "PARSE_CadeiaAprovacaoRC")["jsonata"], "CadeiaAprovacaoRC nao persistiu"
print("DEPLOY 8784 OK (b64=%d). Acoes verificadas:" % n, [c[0] for c in BK.CASES])
