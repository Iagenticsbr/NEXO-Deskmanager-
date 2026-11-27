"""IAG-30 backend (8784): centros de custo hierarquicos (empresa -> unidade -> centro de custo).
Sem alterar schema: a arvore e guardada como eventos na Table 21, chave 'CFG:centros_custo',
JSON em chunks (Campo31) -- ultimo conjunto de chunks por versao (Campo30=versao, Campo29=data).
Acoes:
  ImportarCentrosCusto (master): recebe linhas {empresa,unidade,codigo,descricao,pai,ativo},
    valida colunas, monta a arvore e grava em chunks. Retorna totais + invalidos.
  ListarCentrosCusto (qualquer): le a ultima versao e devolve a arvore + lista achatada (ativos).
Campos minimos por centro: codigo, descricao, pai, ativo (+ empresa, unidade para a hierarquia).
"""

IMPORTAR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T = "https://api.desk.ms/TablesMaestro21"
 out = {"ok": "N", "erro": "", "criados": 0, "invalidos_json": "[]", "versao": ""}
 try:
  linhas = b.get("linhas") or []
  if not isinstance(linhas, list) or not linhas:
   out["erro"] = "Nenhuma linha recebida. Suba uma planilha com as colunas empresa, unidade, codigo, descricao, pai, ativo."
   return out
  validos = []
  invalidos = []
  vistos = set()
  for i, ln in enumerate(linhas):
   if not isinstance(ln, dict):
    invalidos.append({"linha": i + 1, "motivo": "formato invalido"}); continue
   cod = str(ln.get("codigo", "")).strip()
   desc = str(ln.get("descricao", "")).strip()
   if not cod:
    invalidos.append({"linha": ln.get("n", i + 1), "motivo": "codigo vazio"}); continue
   if not desc:
    invalidos.append({"linha": ln.get("n", i + 1), "motivo": "descricao vazia"}); continue
   if cod.lower() in vistos:
    invalidos.append({"linha": ln.get("n", i + 1), "motivo": "codigo duplicado (" + cod + ")"}); continue
   vistos.add(cod.lower())
   ativo = str(ln.get("ativo", "S")).strip().upper()
   ativo = "N" if ativo in ("N", "NAO", "NÃO", "0", "FALSE", "INATIVO") else "S"
   validos.append({"empresa": str(ln.get("empresa", "")).strip(), "unidade": str(ln.get("unidade", "")).strip(),
    "codigo": cod, "descricao": desc, "pai": str(ln.get("pai", "")).strip(), "ativo": ativo})
  if not validos:
   out["erro"] = "Nenhuma linha valida. Verifique as colunas (codigo e descricao obrigatorios)."
   out["invalidos_json"] = _j.dumps(invalidos, ensure_ascii=False)
   return out
  versao = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
  blob = _j.dumps(validos, ensure_ascii=False)
  tam = 6000
  chunks = [blob[j:j + tam] for j in range(0, len(blob), tam)] or [""]
  autor = str(b.get("_nome", "")) or str(b.get("_email", "")) or "master"
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  for idx, ch in enumerate(chunks):
   meta = {"chunk": idx, "total": len(chunks), "n": len(validos)}
   requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "CFG:centros_custo",
    "Campo27": "CentrosCusto", "Campo28": autor, "Campo29": agora, "Campo30": versao + ":" + str(idx) + "/" + str(len(chunks)),
    "Campo31": _j.dumps({"meta": meta, "d": ch}, ensure_ascii=False)}}, timeout=40)
  out["ok"] = "S"
  out["criados"] = len(validos)
  out["versao"] = versao
  out["invalidos_json"] = _j.dumps(invalidos, ensure_ascii=False)
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

LISTAR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "centros_json": "[]", "arvore_json": "{}", "versao": "", "tem_hierarquia": "N"}
 try:
  r = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "CFG:centros_custo", "Ativo": "1"}, timeout=40)
  linhas = [x for x in (r.json() or {}).get("root") or [] if str(x.get("Campo26", "")) == "CFG:centros_custo" and str(x.get("Campo27", "")) == "CentrosCusto"]
  if not linhas:
   out["ok"] = "S"
   return out
  por_versao = {}
  for x in linhas:
   v30 = str(x.get("Campo30", ""))
   versao = v30.split(":", 1)[0]
   try:
    d = _j.loads(x.get("Campo31") or "{}")
   except Exception:
    d = {}
   meta = d.get("meta") or {}
   por_versao.setdefault(versao, {"data": x.get("Campo29", ""), "chunks": {}, "total": meta.get("total", 1)})
   por_versao[versao]["chunks"][int(meta.get("chunk", 0))] = d.get("d", "")
   por_versao[versao]["total"] = meta.get("total", por_versao[versao]["total"])
  versao = sorted(por_versao.keys())[-1]
  info = por_versao[versao]
  blob = "".join(info["chunks"].get(i, "") for i in range(info["total"]))
  try:
   centros = _j.loads(blob) if blob else []
  except Exception:
   centros = []
  ativos = [c for c in centros if str(c.get("ativo", "S")).upper() != "N"]
  arvore = {}
  for c in ativos:
   emp = c.get("empresa") or "(sem empresa)"
   uni = c.get("unidade") or "(sem unidade)"
   arvore.setdefault(emp, {}).setdefault(uni, []).append({"codigo": c.get("codigo"), "descricao": c.get("descricao"), "pai": c.get("pai", "")})
  out["ok"] = "S"
  out["centros_json"] = _j.dumps(ativos, ensure_ascii=False)
  out["arvore_json"] = _j.dumps(arvore, ensure_ascii=False)
  out["versao"] = versao
  out["tem_hierarquia"] = "S" if ativos else "N"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''
