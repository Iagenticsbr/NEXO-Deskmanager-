import sys, json, time, urllib.request, ssl, base64, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from _dm_conn import login
import dm_deploy as dd

CTX = ssl.create_default_context()
TOK = login()
d8, f8, _ = dd.pull("8238", TOK)
CST = {c["key"]: c["value"] for c in f8["constants"]}
SECRET = str(CST["CST_NX_SECRET"]); MASTERS=[x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
FRAMES = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
ADM = FRAMES["adm"]; MASTER = MASTERS[0]

def sign(email, nome="Teste", ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e":email,"n":nome,"x":int(time.time())+ttl},separators=(",",":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(),("nx1."+part).encode(),hashlib.sha256).digest()).decode().rstrip("=")
    return part+"."+sig

def http(url,p):
    req=urllib.request.Request(url.replace("&get=true",""),data=json.dumps(p).encode(),headers={"Content-Type":"application/json"},method="POST")
    return json.loads(urllib.request.urlopen(req,context=CTX,timeout=120).read().decode())

TH={"Authorization":TOK,"Content-Type":"application/json"}
def tbl(path,payload,method="POST"):
    req=urllib.request.Request("https://api.desk.ms/"+path,data=json.dumps(payload).encode(),headers=TH,method=method)
    return urllib.request.urlopen(req,context=CTX,timeout=60).read().decode()

sfx=hex(int(time.time()))[2:].upper()[:8]
pac="PAC-REG36"+sfx; rc="RC-REG36"+sfx+"-01"
sol_email="regressao.iag36.sol@teste.local"; aprovador="Gestor Regressao36"
row={"Chave":"","Campo26":rc,"Campo27":"[TESTE REG] Monitor 27pol","Campo28":"3","Campo29":"alta",
     "Campo30":"1500.00","Campo31":"TI-100","Campo32":"Solicitante Reg36","Campo33":"Aguardando Aprovador Indicado",
     "Campo34":time.strftime("%Y-%m-%d %H:%M:%S"),"Campo37":"TI","Campo48":"[TESTE REG]","Campo51":sol_email,"Campo52":pac}
chave=tbl("TablesMaestro1",{"TTableMaestro":row},"PUT").strip().strip('"')
ev_keys=[]
def put_ev(acao,autor,quando,motivo="",det=None):
    k=tbl("TablesMaestro21",{"TTableMaestro":{"Chave":"","Campo26":pac,"Campo27":acao,"Campo28":autor,
        "Campo29":quando,"Campo30":motivo,"Campo31":json.dumps(det or {},ensure_ascii=False)}},"PUT").strip().strip('"')
    ev_keys.append(k); return k

RES=[]
def ck(nome,cond,extra=""):
    RES.append((nome,bool(cond),extra)); print(("[PASS] " if cond else "[FAIL] ")+nome+(" :: "+str(extra) if extra else ""))

try:
    put_ev("AprovadorIndicadoPendente",aprovador,time.strftime("%Y-%m-%d %H:%M:%S"))
    time.sleep(2)
    r=http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign(MASTER,"Ronaldo Bueno")})
    ck("chamada master ok", r.get("ok")=="S", r.get("erro",""))
    cad=json.loads(r.get("cadeia_json") or "[]")
    ck("etapa1 aprovador indicado presente", cad and cad[0]["etapa"]=="Aprovador indicado")
    ck("etapa1 PENDENTE bate com banco", cad and cad[0]["status"]=="pendente", cad[0]["status"] if cad else "")
    ck("etapa atual + parado_ha", cad and cad[0].get("atual") and cad[0].get("parado_ha"), cad[0].get("parado_ha") if cad else "")
    ck("aprovador correto", cad and cad[0]["aprovador"]==aprovador, cad[0]["aprovador"] if cad else "")
    rs=http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign(sol_email,"Solicitante Reg36")})
    ck("solicitante da RC acessa", rs.get("ok")=="S", rs.get("erro",""))
    rx=http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign("estranho.reg36@teste.local","Estranho")})
    ck("estranho NEGADO (escopo)", rx.get("ok")=="N", rx.get("erro",""))
    ck("sem ctx NEGADO", http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac}).get("ok")=="N")
    put_ev("Delegacao",aprovador,time.strftime("%Y-%m-%d %H:%M:%S"),det={"delegado_para":"Delegado Reg36"})
    time.sleep(2)
    r=http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign(MASTER)})
    cad=json.loads(r.get("cadeia_json") or "[]")
    ck("delegado: status=delegado + nota", cad and cad[0]["status"]=="delegado" and "delegado por" in cad[0].get("nota",""), (cad[0]["status"]+" / "+cad[0].get("nota","")) if cad else "")
    ck("delegado: efetivo=Delegado Reg36", cad and cad[0]["aprovador"]=="Delegado Reg36", cad[0]["aprovador"] if cad else "")
    ck("delegado acessa escopo", http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign("x@x","Delegado Reg36")}).get("ok")=="S")
    for x in [r0 for r0 in json.loads(tbl("TablesMaestro1/lista",{"Pesquisa":pac,"Ativo":"1"})).get("root",[]) if str(r0.get("Campo52"))==pac]:
        up=dict(x); up["Campo33"]="Aberto"; tbl("TablesMaestro1",{"TTableMaestro":up},"PUT")
    put_ev("AprovadoPeloAprovadorIndicado","Delegado Reg36",time.strftime("%Y-%m-%d %H:%M:%S"),det={"itens":1})
    time.sleep(2)
    r=http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign(MASTER)})
    cad=json.loads(r.get("cadeia_json") or "[]")
    ck("APROVADO bate com banco", cad and cad[0]["status"]=="aprovado", cad[0]["status"] if cad else "")
    ck("aprovado: quem aprovou=Delegado Reg36", cad and cad[0]["aprovador"]=="Delegado Reg36", cad[0]["aprovador"] if cad else "")
    ck("status_rc espelha banco (Aberto)", r.get("status_rc")=="Aberto", r.get("status_rc"))
finally:
    try: tbl("TablesMaestro1",{"Chave":chave},"DELETE")
    except Exception as e: print("del rc:",e)
    for k in ev_keys:
        try: tbl("TablesMaestro21",{"Chave":k},"DELETE")
        except Exception: pass
    for x in json.loads(tbl("TablesMaestro1/lista",{"Pesquisa":pac,"Ativo":"1"})).get("root",[]):
        if str(x.get("Campo52"))==pac:
            try: tbl("TablesMaestro1",{"Chave":str(x.get("Chave"))},"DELETE")
            except Exception: pass

fail=[r for r in RES if not r[1]]
print("\n== IAG-36 E2E: %d/%d PASS ==" % (len(RES)-len(fail),len(RES)))
sys.exit(1 if fail else 0)
