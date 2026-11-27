"""Compradores (vinculo comprador<->categoria/time) em eventos na Table 21 (a Table 28 esta travada para lista/escrita)."""
import re

HELPERS = '''
 def _ler_comp(H):
  r = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "COMP:", "Ativo": "1"}, timeout=40)
  ev = [x for x in ((r.json() or {}).get("root") or []) if x.get("Campo27") == "CompradorConfig" and str(x.get("Campo26", "")).startswith("COMP:")]
  ev.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  por = {}
  for x in ev:
   try:
    d = _j.loads(x.get("Campo31") or "{}")
   except Exception:
    d = {}
   op = str(x.get("Campo26", ""))[5:]
   por[op] = {"Chave": op, "Campo26": op, "Campo27": d.get("nome", ""), "Campo28": d.get("email", ""),
    "Campo29": _j.dumps(d.get("categorias") or [], ensure_ascii=False), "Campo30": _j.dumps(d.get("times") or [], ensure_ascii=False),
    "Campo31": "N" if str(d.get("ativo", "S")).upper() == "N" else "S", "Campo32": x.get("Campo29", "")}
  return [v for v in por.values() if v["Campo26"]]
 def _gravar_comp(H, op, nome, email, cats, tms, ativo, por):
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  rr = requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "COMP:" + op, "Campo27": "CompradorConfig",
   "Campo28": por, "Campo29": agora, "Campo30": "", "Campo31": _j.dumps({"nome": nome, "email": email, "categorias": cats, "times": tms, "ativo": ativo}, ensure_ascii=False)}}, timeout=30)
  return rr.status_code == 200 and "erro" not in rr.text[:40]
'''

SALVAR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
''' + HELPERS + '''
 out = {"ok": "N", "erro": "", "chave": ""}
 try:
  chave_operador = str(b.get("chave_operador", "")).strip()
  nome = str(b.get("nome", "")).strip()
  email = str(b.get("email", "")).strip()
  categorias_in = b.get("categorias", [])
  times_in = b.get("times", [])
  por = str(b.get("por", "")).strip()[:80]
  if not chave_operador or not nome:
   out["erro"] = "chave_operador e nome sao obrigatorios"
   return out
  if not isinstance(categorias_in, list):
   categorias_in = []
  if not isinstance(times_in, list):
   times_in = []
  categorias_norm = []
  for c in categorias_in:
   if isinstance(c, dict) and c.get("categoria"):
    categorias_norm.append({"categoria": str(c["categoria"]).strip(), "padrao": bool(c.get("padrao", False))})
  tms = [str(t) for t in times_in if str(t).strip()]
  todas = _ler_comp(H)
  cats_marcadas_padrao = set(c["categoria"] for c in categorias_norm if c["padrao"])
  if cats_marcadas_padrao:
   for outro in todas:
    if str(outro.get("Campo26")) == chave_operador or outro.get("Campo31") == "N":
     continue
    try:
     cats_outro = _j.loads(outro.get("Campo29") or "[]")
    except Exception:
     cats_outro = []
    mudou = False
    for co in cats_outro:
     if isinstance(co, dict) and co.get("categoria") in cats_marcadas_padrao and co.get("padrao"):
      co["padrao"] = False
      mudou = True
    if mudou:
     _gravar_comp(H, str(outro.get("Campo26")), outro.get("Campo27", ""), outro.get("Campo28", ""), cats_outro, _j.loads(outro.get("Campo30") or "[]"), "S", por)
  if not _gravar_comp(H, chave_operador, nome, email, categorias_norm, tms, "S", por):
   out["erro"] = "Falha ao salvar o comprador."
   return out
  out["ok"] = "S"
  out["chave"] = chave_operador
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

REMOVER = '''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
''' + HELPERS + '''
 out = {"ok": "N", "erro": ""}
 try:
  chave = str(b.get("chave", "")).strip()
  if not chave:
   out["erro"] = "chave obrigatoria"
   return out
  row = next((x for x in _ler_comp(H) if str(x.get("Campo26")) == chave), None)
  if not row:
   out["erro"] = "comprador nao encontrado"
   return out
  ok = _gravar_comp(H, chave, row.get("Campo27", ""), row.get("Campo28", ""), _j.loads(row.get("Campo29") or "[]"), _j.loads(row.get("Campo30") or "[]"), "N", str(b.get("por", "")).strip()[:80])
  out["ok"] = "S" if ok else "N"
  if not ok:
   out["erro"] = "Falha ao remover."
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

def listar_patch(code):
    a = code.index("  indice = memoria.get(\"PARSE_Config28\"")
    bb = code.index("  compradores = []")
    code = code[:a] + "  linhas = _ler_comp(H)\n" + code[bb:]
    code = code.replace("import requests, json as _j\n", "import requests, json as _j, datetime\n", 1)
    marca = ' H = {"Authorization": token, "Content-Type": "application/json"}\n'
    assert code.count(marca) == 1
    code = code.replace(marca, marca + HELPERS, 1)
    # "chave" devolvida = chave_operador
    assert 'compradores.append({"chave": str(x.get("Chave")),' in code
    return code

EV_RX = None
NEW_ROWS28 = '''  if tid == 28:
   r28 = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "COMP:", "Ativo": "1"}, timeout=30)
   import json as _j28
   ev28 = [x for x in ((r28.json() or {}).get("root") or []) if x.get("Campo27") == "CompradorConfig" and str(x.get("Campo26", "")).startswith("COMP:")]
   ev28.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   por28 = {}
   for x28 in ev28:
    try:
     d28 = _j28.loads(x28.get("Campo31") or "{}")
    except Exception:
     d28 = {}
    op28 = str(x28.get("Campo26", ""))[5:]
    por28[op28] = {"Chave": op28, "Campo26": op28, "Campo27": d28.get("nome", ""), "Campo28": d28.get("email", ""),
     "Campo29": _j28.dumps(d28.get("categorias") or [], ensure_ascii=False), "Campo31": "N" if str(d28.get("ativo", "S")).upper() == "N" else "S"}
   return [v for v in por28.values() if v["Campo26"]]
'''

def patch_8195_rows28(code):
    a = code.index("  if tid == 28:")
    bb = code.index("   return out28\n") + len("   return out28\n")
    return code[:a] + NEW_ROWS28 + code[bb:]
