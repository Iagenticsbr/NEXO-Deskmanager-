"""IAG-30 teste E2E: importa centros de custo (master), lista (master e usuario qualquer),
confirma hierarquia + ocultar inativos, e limpa os eventos CFG:centros_custo criados.
"""
import sys, json, io, time, base64, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import urllib.request, ssl
from dm_deploy import pull
from _dm_conn import login

d, f, tok = pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET = C["CST_NX_SECRET"]
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
URL = FR["adm"]
ctx = ssl.create_default_context()
TOKEN = login()
TH = {"Authorization": TOKEN, "Content-Type": "application/json"}
MASTER = [x.strip() for x in str(C["CST_NX_MASTERS"]).split(",") if x.strip()][0]


def sign(email, nome="X"):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def call(payload, email=None, nome="X"):
    if email is not None:
        payload["ctx"] = sign(email, nome)
    r = urllib.request.Request(URL.replace("&get=true", ""), data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(urllib.request.urlopen(r, context=ctx, timeout=170).read().decode("utf-8", "replace"))
    except Exception as e:
        return {"_erro": str(e)}


def tbl_lista(n, q=""):
    r = urllib.request.Request("https://api.desk.ms/TablesMaestro%d/lista" % n, data=json.dumps({"Pesquisa": q, "Ativo": "1"}).encode(), headers=TH, method="POST")
    return json.loads(urllib.request.urlopen(r, context=ctx, timeout=60).read().decode()).get("root") or []


def tbl_del(n, chave):
    r = urllib.request.Request("https://api.desk.ms/TablesMaestro%d" % n, data=json.dumps({"Chave": chave}).encode(), headers=TH, method="DELETE")
    urllib.request.urlopen(r, context=ctx, timeout=60).read()


o = io.open("iag30_e2e_out.txt", "w", encoding="utf-8")
res = {}
# linhas simulando planilha CSV: empresa;unidade;codigo;descricao;pai;ativo
linhas = [
    {"n": 2, "empresa": "[TESTE REG] Acme", "unidade": "Matriz", "codigo": "TI-100", "descricao": "Tecnologia", "pai": "", "ativo": "S"},
    {"n": 3, "empresa": "[TESTE REG] Acme", "unidade": "Matriz", "codigo": "TI-110", "descricao": "Infraestrutura", "pai": "TI-100", "ativo": "S"},
    {"n": 4, "empresa": "[TESTE REG] Acme", "unidade": "Filial SP", "codigo": "ADM-200", "descricao": "Administrativo", "pai": "", "ativo": "S"},
    {"n": 5, "empresa": "[TESTE REG] Acme", "unidade": "Filial SP", "codigo": "OLD-900", "descricao": "Centro desativado", "pai": "", "ativo": "N"},
    {"n": 6, "empresa": "[TESTE REG] Acme", "unidade": "Matriz", "codigo": "", "descricao": "sem codigo", "pai": "", "ativo": "S"},
]
try:
    # 1) nao-master nao importa
    neg = call({"acao": "ImportarCentrosCusto", "linhas": linhas}, email="naomaster.reg@teste.local")
    res["nao_master_negado"] = neg.get("ok") == "N"
    o.write("1 nao-master -> %s\n" % json.dumps(neg, ensure_ascii=False)[:160])
    # 2) master importa
    imp = call({"acao": "ImportarCentrosCusto", "linhas": linhas}, email=MASTER, nome="Ronaldo Bueno")
    o.write("\n2 import master -> %s\n" % json.dumps(imp, ensure_ascii=False)[:400])
    res["importou"] = imp.get("ok") == "S"
    res["criados_4"] = str(imp.get("criados")) == "4"  # 4 validos (1 sem codigo invalido)
    inval = json.loads(imp.get("invalidos_json") or "[]") if imp.get("ok") == "S" else []
    res["detectou_invalido"] = len(inval) == 1
    time.sleep(3)
    # 3) listar como usuario qualquer (RC form usa isso) -> arvore + oculta inativo
    L = call({"acao": "ListarCentrosCusto"}, email="usuario.comum.reg@teste.local")
    o.write("\n3 listar (qualquer) -> %s\n" % json.dumps(L, ensure_ascii=False)[:700])
    res["listou_qualquer"] = L.get("ok") == "S" and L.get("tem_hierarquia") == "S"
    centros = json.loads(L.get("centros_json") or "[]") if L.get("ok") == "S" else []
    cods = {c.get("codigo") for c in centros}
    res["oculta_inativo"] = "OLD-900" not in cods and "TI-100" in cods
    arvore = json.loads(L.get("arvore_json") or "{}") if L.get("ok") == "S" else {}
    emp = "[TESTE REG] Acme"
    res["hierarquia_ok"] = emp in arvore and "Matriz" in arvore.get(emp, {}) and "Filial SP" in arvore.get(emp, {})
    o.write("\narvore=%s\n" % json.dumps(arvore, ensure_ascii=False)[:500])
finally:
    evs = [x for x in tbl_lista(21, "CFG:centros_custo") if str(x.get("Campo26")) == "CFG:centros_custo" and str(x.get("Campo27")) == "CentrosCusto"]
    # so remove os da nossa versao de teste (contem [TESTE REG] no Campo31)
    rm = [x for x in evs if "[TESTE REG]" in str(x.get("Campo31", ""))]
    for x in rm:
        try:
            tbl_del(21, str(x.get("Chave")))
        except Exception:
            pass
    o.write("\nLIMPEZA: %d eventos CFG:centros_custo de teste removidos\n" % len(rm))

o.write("\n== RESULTADO ==\n")
todos = all(res.get(k) for k in ("nao_master_negado", "importou", "criados_4", "detectou_invalido", "listou_qualquer", "oculta_inativo", "hierarquia_ok"))
for k, v in res.items():
    o.write("  %s: %s\n" % (k, v))
o.write("\nTODOS: %s\n" % todos)
o.close()
print("DONE todos=%s" % todos)
