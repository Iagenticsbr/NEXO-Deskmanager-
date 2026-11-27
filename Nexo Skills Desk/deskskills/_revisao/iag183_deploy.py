import sys, json, time, ast
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
from iag183_backend import LISTAR, DESTRAVAR

for nm, code in (("ListarRCsTravadas", LISTAR), ("DestravarRC", DESTRAVAR)):
    ast.parse(code.split("\n", 1)[1])
print("ast.parse OK (2 acoes)")

APPLY = "--apply" in sys.argv
base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
rm_l = {"ok": "", "erro": "", "travadas_json": "", "x_dias": ""}
rm_d = {"ok": "", "erro": "", "notificacao": ""}

VALIDOS_OLD = 'VALIDOS = ("master", "comprador", "gestor")'
VALIDOS_NEW = 'VALIDOS = ("master", "comprador", "gestor", "superaprovador")'
PERM_OLD = ' PERMITIDAS = ("aprovacao_gestor",)'
PERM_NEW = ' PERMITIDAS = ("aprovacao_gestor", "destravar_dias")'
# SalvarConfigNexo: support numeric valor for destravar_dias
SALVAR_OLD = '  ativo = "S" if str(b.get("ativo", "N")).upper() in ("S", "1", "TRUE", "ON") else "N"\n  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")\n  rr = requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "CFG:" + chave, "Campo27": "ConfigNexo",\n   "Campo28": str(b.get("por", ""))[:80], "Campo29": agora, "Campo30": "", "Campo31": _j.dumps({"ativo": ativo}, ensure_ascii=False)}}, timeout=30)'
SALVAR_NEW = '  ativo = "S" if str(b.get("ativo", "N")).upper() in ("S", "1", "TRUE", "ON") else "N"\n  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")\n  if chave == "destravar_dias":\n   try:\n    _val = int(b.get("valor", 3))\n   except Exception:\n    _val = 3\n   if _val < 1:\n    _val = 1\n   _payload = {"valor": _val}\n  else:\n   _payload = {"ativo": ativo}\n  rr = requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "CFG:" + chave, "Campo27": "ConfigNexo",\n   "Campo28": str(b.get("por", ""))[:80], "Campo29": agora, "Campo30": "", "Campo31": _j.dumps(_payload, ensure_ascii=False)}}, timeout=30)'

def apply_all(fluxo):
    names = {b["name"]: b for b in fluxo["config"]}
    paths = fluxo["tree"].split(";")
    for acao, code, rm in (("ListarRCsTravadas", LISTAR, rm_l), ("DestravarRC", DESTRAVAR, rm_d)):
        if "PARSE_" + acao in names:
            names["PARSE_" + acao]["jsonata"] = code
        else:
            fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
            fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": code})
            paths.append(base + ".CASE_" + acao)
            paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    fluxo["tree"] = ";".join(paths)
    # VALIDOS in ListarPerfis + SalvarPerfil
    for nm in ("PARSE_ListarPerfis", "PARSE_SalvarPerfil"):
        bb = next(b for b in fluxo["config"] if b["name"] == nm)
        if VALIDOS_OLD in bb["jsonata"]:
            bb["jsonata"] = bb["jsonata"].replace(VALIDOS_OLD, VALIDOS_NEW)
    # ConfigNexo PERMITIDAS + valor (SalvarConfigNexo)
    sc = next(b for b in fluxo["config"] if b["name"] == "PARSE_SalvarConfigNexo")
    if PERM_OLD in sc["jsonata"]:
        sc["jsonata"] = sc["jsonata"].replace(PERM_OLD, PERM_NEW, 1)
    if SALVAR_OLD in sc["jsonata"]:
        sc["jsonata"] = sc["jsonata"].replace(SALVAR_OLD, SALVAR_NEW, 1)
    return fluxo

def done(fluxo):
    names = {b["name"] for b in fluxo["config"]}
    if not ({"PARSE_ListarRCsTravadas", "PARSE_DestravarRC"} <= names):
        return False
    sc = next(b for b in fluxo["config"] if b["name"] == "PARSE_SalvarConfigNexo")["jsonata"]
    lp = next(b for b in fluxo["config"] if b["name"] == "PARSE_ListarPerfis")["jsonata"]
    return ("destravar_dias" in sc) and ("superaprovador" in lp)

if not APPLY:
    d, fluxo, tok = dd.pull("8784")
    apply_all(fluxo)
    for nm in ("PARSE_SalvarConfigNexo", "PARSE_ListarPerfis", "PARSE_SalvarPerfil"):
        ast.parse(next(b for b in fluxo["config"] if b["name"] == nm)["jsonata"].split("\n", 1)[1])
    print("DRY RUN ok: patches aplicados em memoria + ast OK"); sys.exit(0)

for c in range(1, 15):
    d, fluxo, tok = dd.pull("8784")
    if done(fluxo):
        print("IAG-183 backend PERSISTED (cycle %d)" % c); break
    apply_all(fluxo)
    for nm in ("PARSE_SalvarConfigNexo",):
        ast.parse(next(b for b in fluxo["config"] if b["name"] == nm)["jsonata"].split("\n", 1)[1])
    dd.put("8784", fluxo, tok)
    time.sleep(5)
else:
    print("FALHOU"); sys.exit(1)
