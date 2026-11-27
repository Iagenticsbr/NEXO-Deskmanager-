"""Fix 2026-10-07: RFQs sumiam. Visibilidade por categoria so restringe se o MASTER configurou categorias;
master (ctx assinado) ve tudo; erro/sem config => mostra tudo. Deploy no 8195 (Listar, Dossie, PARSE_ConfigNX, front)."""
import sys, json
from dm_deploy import pull, backup, put, node_check

HELPER = '''
 def _nx_visibilidade(memoria, H, _rows, b):
  import base64, hmac, hashlib, json as _jv, time
  info = {"email": "", "perfis": [], "ctx_ok": False, "sem_vinculo": False}
  try:
   cfg = memoria.get("PARSE_ConfigNX", {}) or {}
   sec = str(cfg.get("nx_secret") or "")
   masters = [x.strip().lower() for x in str(cfg.get("nx_masters") or "").split(",") if x.strip()]
   email = ""
   ctx = str(b.get("ctx") or "")
   if sec and "." in ctx:
    part, sig = ctx.rsplit(".", 1)
    esp = base64.urlsafe_b64encode(hmac.new(sec.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    if hmac.compare_digest(esp, sig):
     dd = _jv.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)).decode())
     if int(dd.get("x", 0)) >= time.time():
      email = str(dd.get("e", "")).strip().lower()
      info["ctx_ok"] = True
   info["email"] = email
   if email and email in masters:
    info["perfis"] = ["master"]
    return None, info
   if (not info["ctx_ok"]) and str(b.get("papel", "")).strip().lower() == "gestor":
    return None, info
   chave_op = str(b.get("chaveOperador", "")).strip()
   vinculo = None
   for x in _rows(H, 28):
    if str(x.get("Campo31", "S")).upper() == "N":
     continue
    if (email and str(x.get("Campo28", "")).strip().lower() == email) or (chave_op and str(x.get("Campo26")) == chave_op):
     vinculo = x
     break
   cats = set()
   if vinculo:
    for c in _jv.loads(vinculo.get("Campo29") or "[]"):
     if isinstance(c, dict) and c.get("categoria"):
      cats.add(str(c.get("categoria")).strip().lower())
   if not cats:
    info["sem_vinculo"] = True
    return None, info
   info["perfis"] = ["comprador"]
   return cats, info
  except Exception:
   return None, info
'''

LISTAR_INI = "  # IAG-37: filtro de visibilidade por categoria do comprador logado\n"
LISTAR_FIM = "   except Exception:\n    categorias_comprador = set()\n"
LISTAR_NOVO = ("  # IAG-37 (rev. 2026-10-07): so restringe quando o MASTER vinculou categorias a este comprador.\n"
               "  # Master, sem vinculo, sem identidade ou erro => mostra TUDO (nunca esconder RFQs por falta de configuracao).\n"
               "  categorias_comprador, _quem = _nx_visibilidade(memoria, H, _rows, b)\n")
DOSSIE_INI = "  # IAG-37: comprador nao acessa por chaveRFQ direta uma RFQ fora das suas categorias\n"
DOSSIE_FIM = "   except Exception:\n    pass\n"
DOSSIE_NOVO = ("  # IAG-37 (rev. 2026-10-07): so bloqueia se o master vinculou categorias a este comprador\n"
               "  categorias_comprador, _quem = _nx_visibilidade(memoria, H, _rows, b)\n"
               "  if categorias_comprador is not None:\n"
               "   if str(q.get(\"Campo38\") or \"\").strip().lower() not in categorias_comprador:\n"
               "    out[\"erro\"] = \"RFQ nao encontrada\"\n"
               "    return out\n")


def troca(code, ini, fim, novo):
    a = code.index(ini)
    b = code.index(fim, a) + len(fim)
    return code[:a] + novo + code[b:]


def patch_py(code, ini, fim, novo):
    assert "_nx_visibilidade" not in code
    code = troca(code, ini, fim, novo)
    marca = "\n import json"
    assert code.count(marca) == 1, code.count(marca)
    code = code.replace(marca, HELPER + marca, 1)
    compile(code.split("\n", 1)[1], "blk", "exec")
    return code


def patch_html(h):
    a = "var d=await api(W95,{acao:'Listar',chaveOperador:chOp,papel:(souGestor?'gestor':'')});"
    assert h.count(a) == 1
    h = h.replace(a, "var d=await api(W95,{acao:'Listar',chaveOperador:chOp,papel:(souGestor?'gestor':''),ctx:((window.NX_CTX&&window.NX_CTX.ctx)||'')});")
    a = "return {chaveOperador:o,papel:g?'gestor':''}}"
    assert h.count(a) == 1
    h = h.replace(a, "return {chaveOperador:o,papel:g?'gestor':'',ctx:((window.NX_CTX&&window.NX_CTX.ctx)||'')}}")
    return h


def main(apply):
    d, fluxo, token = pull("8195")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    d8238, f8238, _ = pull("8238", token)
    cst = {c["key"]: c["value"] for c in f8238["constants"]}
    by = {b["name"]: b for b in fluxo["config"]}
    assert "PARSE_ConfigNX" not in by
    by["PARSE_Listar"]["jsonata"] = patch_py(by["PARSE_Listar"]["jsonata"], LISTAR_INI, LISTAR_FIM, LISTAR_NOVO)
    by["PARSE_Listar"]["jsonata"] = by["PARSE_Listar"]["jsonata"].replace(
        '"filtro_aplicado": categorias_comprador is not None}', '"filtro_aplicado": categorias_comprador is not None,\n   "sem_vinculo": bool(_quem.get("sem_vinculo")), "perfil_resolvido": _quem.get("perfis", [])}')
    assert '"sem_vinculo": bool(' in by["PARSE_Listar"]["jsonata"]
    compile(by["PARSE_Listar"]["jsonata"].split("\n", 1)[1], "listar", "exec")
    by["PARSE_Dossie"]["jsonata"] = patch_py(by["PARSE_Dossie"]["jsonata"], DOSSIE_INI, DOSSIE_FIM, DOSSIE_NOVO)
    by["PARSE_Page_Html"]["jsonata"] = patch_html(by["PARSE_Page_Html"]["jsonata"])
    node_check(by["PARSE_Page_Html"]["jsonata"], "8195vis")
    # bloco de config + arvore + constantes
    fluxo["config"].append({"name": "PARSE_ConfigNX", "jsonata": '{\n  "nx_secret": {{CST_NX_SECRET}},\n  "nx_masters": {{CST_NX_MASTERS}}\n}',
                            "response_model": {"nx_secret": "", "nx_masters": ""}})
    paths = fluxo["tree"].split(";")
    pref = "BEGIN_init.PARSE_Authorization"
    novo = []
    for p in paths:
        if p == pref or p.startswith(pref + "."):
            p = "BEGIN_init.PARSE_ConfigNX." + p[len("BEGIN_init."):]
        novo.append(p)
    i = novo.index("BEGIN_init")
    novo.insert(i + 1, "BEGIN_init.PARSE_ConfigNX")
    fluxo["tree"] = ";".join(novo)
    assert len(set(novo)) == len(novo)
    keys = {c["key"]: c for c in fluxo["constants"]}
    for k in ("CST_NX_SECRET", "CST_NX_MASTERS"):
        if k in keys:
            keys[k]["value"] = cst[k]
        else:
            fluxo["constants"].append({"key": k, "value": cst[k]})
    difs = [x["name"] for x in fluxo["config"] if x["name"] not in [o["name"] for o in orig["config"]] or x != next(o for o in orig["config"] if o["name"] == x["name"])]
    print("blocos alterados/novos:", difs, "| caminhos:", len(paths), "->", len(novo))
    if not apply:
        return
    bk = backup("8195", d, "REV-8195-VIS")
    n = put("8195", fluxo, token)
    d2, f2, _ = pull("8195", token)
    b2 = {b["name"]: b for b in f2["config"]}
    assert "_nx_visibilidade" in b2["PARSE_Listar"]["jsonata"] and "PARSE_ConfigNX" in b2 and "BEGIN_init.PARSE_ConfigNX.PARSE_Authorization" in f2["tree"]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
