"""IAG-44/IAG-43 backend: deriva status_detalhado, dias_aberto, data_criacao_rfq, criticidade e KPIs
no PARSE_Listar do 8195, SEM alterar schema e SEM mexer na regra de visibilidade (IAG-37).
Uso: python b1_iag44_backend.py [--apply]
"""
import sys, json
from dm_deploy import pull, backup, put, bloco

# Helper aninhado a ser injetado dentro de logica() (antes de 'import json' do corpo)
HELPER = '''
 def _dias_desde(dstr):
  import datetime
  s = str(dstr or "").strip()
  if not s:
   return None
  for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
   try:
    d = datetime.datetime.strptime(s[:len(datetime.datetime.now().strftime(fmt))], fmt)
    return max(0, (datetime.datetime.now() - d).days)
   except Exception:
    continue
  return None
 def _criticidade(urg):
  # Selo de criticidade derivado da urgencia da RC (Table 26 Campo30 / Table 1 Campo29).
  u = str(urg or "").strip().lower()
  if not u:
   return {"nivel": 0, "rotulo": "", "urgencia": ""}
  if any(k in u for k in ("critic", "urgent", "emergenc", "altiss", "muito alta")):
   return {"nivel": 3, "rotulo": "Critica", "urgencia": str(urg)}
  if any(k in u for k in ("alta", "high", "priorit")):
   return {"nivel": 2, "rotulo": "Alta", "urgencia": str(urg)}
  if any(k in u for k in ("media", "normal", "medium")):
   return {"nivel": 1, "rotulo": "Media", "urgencia": str(urg)}
  if any(k in u for k in ("baixa", "low")):
   return {"nivel": 0, "rotulo": "Baixa", "urgencia": str(urg)}
  return {"nivel": 1, "rotulo": str(urg), "urgencia": str(urg)}
 def _status_detalhado(st, n_conv, n_resp, n_prop_env, tem_oc, oc_status, tem_setup, tem_venc):
  # Status de RFQ DERIVADO (IAG-44), sem alterar schema. Fonte: convites(6), propostas(7),
  # status(26), OC(11), setup/snapshot(25). O campo "status" cru continua existindo (compat).
  s = str(st or "").strip().lower()
  ocs = str(oc_status or "").strip().lower()
  if any(k in s for k in ("cancel",)):
   return "cancelada"
  if tem_oc or "enviada ao erp" in ocs:
   return "fechada"
  if "cotacao aprovada" in s or "cotacao vencedora" in s or tem_venc:
   return "em aprovacao" if not tem_oc else "fechada"
  if n_prop_env > 0:
   if n_conv > 0 and n_resp >= n_conv:
    return "propostas preenchidas"
   return "aguardando propostas"
  if n_conv > 0:
   return "convites enviados"
  if tem_setup:
   return "em setup"
  return "rascunho"
'''

ANCHOR = "\n  rfqs = _rows(H, 26)"  # ponto do corpo (apos try:) -- helper vai antes de 'import json'
IMPORT_MARK = "\n import json\n b = memoria.get"

# Substituir o bloco que monta item_lista para enriquecer com os campos novos
OLD_ITEM = ('''   item_lista = {"chave": str(q.get("Chave")), "rfq": code, "rc": q.get("Campo26", ""), "item": q.get("Campo28", ""),
    "qtd": q.get("Campo29", ""), "valor": q.get("Campo31", ""), "status": q.get("Campo33", ""),
    "solicitante": q.get("Campo34", ""), "urgencia": q.get("Campo30", ""),
    "convidados": len(cv), "respondidos": len([c for c in cv if str(c.get("Campo34", "")).lower() == "respondido"]),
    "propostas": len(pp), "oc": (oc[0].get("Campo26", "") if oc else ""), "oc_status": (oc[0].get("Campo35", "") if oc else ""),
    "categoria": q.get("Campo38", "")}''')

NEW_ITEM = ('''   n_resp = len([c for c in cv if str(c.get("Campo34", "")).lower() == "respondido"])
   n_prop_env = len([p for p in pp if str(p.get("Campo33", "")).strip().lower() not in ("", "rascunho")])
   tem_venc = any(str(p.get("Campo33", "")).strip().lower() == "vencedora" for p in pp)
   tem_oc = len(oc) > 0
   oc_status_v = (oc[0].get("Campo35", "") if oc else "")
   tem_setup = str(q.get("Campo27", "")) in setup_rfqs
   data_criacao = q.get("Campo35", "")
   dias_ab = _dias_desde(data_criacao)
   crit = _criticidade(q.get("Campo30", ""))
   stat_det = _status_detalhado(q.get("Campo33", ""), len(cv), n_resp, n_prop_env, tem_oc, oc_status_v, tem_setup, tem_venc)
   aberta = stat_det not in ("fechada", "cancelada")
   item_lista = {"chave": str(q.get("Chave")), "rfq": code, "rc": q.get("Campo26", ""), "item": q.get("Campo28", ""),
    "qtd": q.get("Campo29", ""), "valor": q.get("Campo31", ""), "status": q.get("Campo33", ""),
    "solicitante": q.get("Campo34", ""), "urgencia": q.get("Campo30", ""),
    "convidados": len(cv), "respondidos": n_resp,
    "propostas": len(pp), "oc": (oc[0].get("Campo26", "") if oc else ""), "oc_status": oc_status_v,
    "categoria": q.get("Campo38", ""),
    "status_detalhado": stat_det, "data_criacao_rfq": data_criacao, "dias_aberto": dias_ab,
    "criticidade": crit["rotulo"], "criticidade_nivel": crit["nivel"],
    "fornecedores_cotados": n_prop_env, "aberta": aberta}''')

# Precisamos de 'setup_rfqs' (RFQs com snapshot na Table 25) e de 'props' por RFQ ja existe.
# Inserir leitura da Table 25 logo apos a leitura de rfqs.
OLD_READS = "  rfqs = _rows(H, 26)\n  convs = _rows(H, 6)\n  props = _rows(H, 7)\n  ocs = _rows(H, 11)"
NEW_READS = ("  rfqs = _rows(H, 26)\n  convs = _rows(H, 6)\n  props = _rows(H, 7)\n  ocs = _rows(H, 11)\n"
             "  snaps = _rows(H, 25)\n  setup_rfqs = set(str(s.get(\"Campo26\")) for s in snaps if (s.get(\"Campo27\") or \"\").strip() not in (\"\", \"{}\"))")

# KPIs no dump: calcular sobre a lista visivel (bate com a contagem da lista)
OLD_DUMP = '''  out["dados_json"] = json.dumps({"rcs_sem_rfq": rcs_sem, "rfqs": lista, "templates": templates,'''
NEW_DUMP = ('''  _abertas = [x for x in lista if x.get("aberta")]
  _criticos = [x for x in _abertas if int(x.get("criticidade_nivel") or 0) >= 3]
  _prazos = [int(x.get("dias_aberto")) for x in _abertas if x.get("dias_aberto") is not None]
  kpis = {"abertas": len(_abertas), "itens_criticos": len(_criticos),
   "prazo_medio_dias": (int(round(sum(_prazos) / len(_prazos))) if _prazos else 0), "total": len(lista)}
  out["dados_json"] = json.dumps({"rcs_sem_rfq": rcs_sem, "rfqs": lista, "templates": templates, "kpis": kpis,''')


def main(apply):
    d, fluxo, token = pull("8195")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    by = {b["name"]: b for b in fluxo["config"]}
    code = by["PARSE_Listar"]["jsonata"]
    assert "status_detalhado" not in code, "ja aplicado"
    assert code.count(OLD_READS) == 1, "ancora OLD_READS"
    code = code.replace(OLD_READS, NEW_READS, 1)
    assert code.count(OLD_ITEM) == 1, "ancora OLD_ITEM"
    code = code.replace(OLD_ITEM, NEW_ITEM, 1)
    assert code.count(OLD_DUMP) == 1, "ancora OLD_DUMP"
    code = code.replace(OLD_DUMP, NEW_DUMP, 1)
    assert code.count(IMPORT_MARK) == 1, "ancora IMPORT_MARK"
    code = code.replace(IMPORT_MARK, HELPER + IMPORT_MARK, 1)
    # valida compilacao do corpo (sem a 1a linha diretiva)
    compile(code.split("\n", 1)[1], "listar", "exec")
    by["PARSE_Listar"]["jsonata"] = code
    difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
    assert difs == ["PARSE_Listar"], difs
    print("PARSE_Listar: %d -> %d bytes; so esse bloco mudou; compile OK" % (len(orig["config"][[o["name"] for o in orig["config"]].index("PARSE_Listar")]["jsonata"]), len(code)))
    if not apply:
        return
    bk = backup("8195", d, "IAG-44-BE-8195")
    n = put("8195", fluxo, token)
    d2, f2, _ = pull("8195", token)
    assert "status_detalhado" in bloco(f2, "PARSE_Listar")["jsonata"], "verificacao pos-PUT falhou"
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
