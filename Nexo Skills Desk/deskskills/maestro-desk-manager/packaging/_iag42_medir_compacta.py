import json, urllib.parse, base64, glob
from _dm_conn import login, api_post, HOST_ENV

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
fluxo = json.loads(json.loads(raw)["TMaestro"]["Fluxo"])

# _cfg verbosa atual (marcador _snap_to_cfg) — precisamos do texto exato para trocar.
# Vamos localizar a def _cfg atual num bloco e medir seu tamanho.
b = next(x for x in fluxo["config"] if x["name"] == "PARSE_Mapa")
src = b["jsonata"]
i = src.find(" def _cfg(H):")
# fim: proxima linha ' def ' apos _cfg, ou onde retorna rows[0]
j = src.find("return rows[0] if rows else {}", i)
verbosa = src[i:j+len("return rows[0] if rows else {}")]
print("Tamanho _cfg verbosa (1 copia):", len(verbosa))

COMPACTA = ''' def _cfg(H):
  import json as _j
  _M={"email_envio":"Campo26","prazo_resposta":"Campo1","min_cotacoes":"Campo2","peso_preco":"Campo3","peso_prazo":"Campo4","peso_condicoes":"Campo5","fup_intervalo":"Campo6","fup_max":"Campo7","peso_historico":"Campo8","prazo_max_entrega":"Campo9","peso_qualidade":"Campo10","erp_endpoint":"Campo27","erp_auth":"Campo28","instrucoes_mapa":"Campo29","prazos_pagamento_aceitos":"Campo30","regras_aceite":"Campo31","acompanhar_oc_endpoint":"Campo37","erp_resp_map":"Campo38"}
  try:
   _bi=memoria.get("BEGIN_init",{}); _rk=str(_bi.get("chaveRFQ") or "").strip()
   if not _rk:
    _cf=str(_bi.get("chaveFornecedorRFQ") or "").strip()
    if _cf:
     for _c in _rows(H,6):
      if str(_c.get("Chave"))==_cf: _rk=str(_c.get("Campo26") or "").strip(); break
   if not _rk:
    _oc=str(_bi.get("chaveOC") or "").strip()
    if _oc:
     for _o in _rows(H,11):
      if str(_o.get("Chave"))==_oc or str(_o.get("Campo26"))==_oc: _rk=str(_o.get("Campo27") or _o.get("Campo26") or "").strip(); break
   if _rk:
    for _s in _rows(H,25):
     if str(_s.get("Campo26"))==_rk:
      _sn=_j.loads(_s.get("Campo27") or "{}"); return {_M[k]:_sn.get(k,"") for k in _M}
  except Exception: pass
  rows=_rows(H,8); return rows[0] if rows else {}'''
print("Tamanho _cfg compacta (1 copia):", len(COMPACTA))
print("Economia por copia:", len(verbosa) - len(COMPACTA), "x10 =", (len(verbosa)-len(COMPACTA))*10)

# simular substituicao em todos os blocos e medir b64
n = 0
for bl in fluxo["config"]:
    s = bl.get("jsonata")
    if s and verbosa in s:
        bl["jsonata"] = s.replace(verbosa, COMPACTA); n += 1
fb = base64.b64encode(urllib.parse.quote(json.dumps(fluxo, ensure_ascii=False), safe='').encode()).decode()
print("Blocos trocados:", n)
print("NOVO b64 do 8495:", len(fb), "(era 238036)")
