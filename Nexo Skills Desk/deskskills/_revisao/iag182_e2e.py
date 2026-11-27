import sys, json, time, urllib.request, ssl, base64, hmac, hashlib, datetime
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from _dm_conn import login
import dm_deploy as dd

CTX=ssl.create_default_context(); TOK=login()
d8,f8,_=dd.pull("8238",TOK); CST={c["key"]:c["value"] for c in f8["constants"]}
SECRET=str(CST["CST_NX_SECRET"]); MASTERS=[x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
FRAMES=json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode()); ADM=FRAMES["adm"]; MASTER=MASTERS[0]

def sign(e,n="T",ttl=3600):
    p=base64.urlsafe_b64encode(json.dumps({"e":e,"n":n,"x":int(time.time())+ttl},separators=(",",":")).encode()).decode().rstrip("=")
    s=base64.urlsafe_b64encode(hmac.new(SECRET.encode(),("nx1."+p).encode(),hashlib.sha256).digest()).decode().rstrip("=")
    return p+"."+s
def http(u,p):
    r=urllib.request.Request(u.replace("&get=true",""),data=json.dumps(p).encode(),headers={"Content-Type":"application/json"},method="POST")
    return json.loads(urllib.request.urlopen(r,context=CTX,timeout=120).read().decode())
TH={"Authorization":TOK,"Content-Type":"application/json"}
def tbl(path,payload,method="POST"):
    r=urllib.request.Request("https://api.desk.ms/"+path,data=json.dumps(payload).encode(),headers=TH,method=method)
    return urllib.request.urlopen(r,context=CTX,timeout=60).read().decode()

# titular = a GESTOR profile user. Need gestor perfil so guard('gestor') passes for SalvarAusencia.
# We'll grant a temporary gestor profile for the titular test email, then revoke.
tit_email="regressao.iag182.tit@teste.local"; tit_nome="Titular Reg182"
deleg_nome="Delegado Reg182"
# grant gestor to titular (SalvarPerfil is master)
http(ADM,{"acao":"SalvarPerfil","email":tit_email,"nome":tit_nome,"chave_operador":"REG182T","perfis":["gestor"],"alias":tit_nome,"ctx":sign(MASTER)})
time.sleep(2)

sfx=hex(int(time.time()))[2:].upper()[:8]
pac="PAC-REG182"+sfx; rc="RC-REG182"+sfx+"-01"
sol_email="regressao.iag182.sol@teste.local"
row={"Chave":"","Campo26":rc,"Campo27":"[TESTE REG] Cadeira ergo","Campo28":"2","Campo29":"media","Campo30":"900.00",
     "Campo31":"ADM-200","Campo32":"Solicitante Reg182","Campo33":"Aguardando Aprovador Indicado",
     "Campo34":time.strftime("%Y-%m-%d %H:%M:%S"),"Campo37":"Mobiliario","Campo48":"[TESTE REG]","Campo51":sol_email,"Campo52":pac}
chave=tbl("TablesMaestro1",{"TTableMaestro":row},"PUT").strip().strip('"')
ev=[]
def put_ev(acao,autor,det=None,motivo=""):
    k=tbl("TablesMaestro21",{"TTableMaestro":{"Chave":"","Campo26":pac,"Campo27":acao,"Campo28":autor,
        "Campo29":time.strftime("%Y-%m-%d %H:%M:%S"),"Campo30":motivo,"Campo31":json.dumps(det or {},ensure_ascii=False)}},"PUT").strip().strip('"'); ev.append(k); return k

RES=[]
def ck(n,c,x=""):
    RES.append((n,bool(c),x)); print(("[PASS] " if c else "[FAIL] ")+n+(" :: "+str(x) if x else ""))

aus_keys=[]
try:
    put_ev("AprovadorIndicadoPendente",tit_nome)
    time.sleep(2)
    hoje=datetime.date.today(); ini=(hoje-datetime.timedelta(days=1)).strftime("%Y-%m-%d"); fim=(hoje+datetime.timedelta(days=5)).strftime("%Y-%m-%d")
    # 1) delegado = solicitante -> rejeitado? Nao: SalvarAusencia so impede delegado==titular. Restricao delegado!=solicitante e no roteamento.
    # salvar ausencia ativa com delegado valido
    r=http(ADM,{"acao":"SalvarAusencia","inicio":ini,"fim":fim,"delegado":deleg_nome,"ctx":sign(tit_email,tit_nome)})
    ck("SalvarAusencia ok", r.get("ok")=="S", r.get("erro",""))
    ck("transferiu pendencia aberta", int(r.get("transferidas",0))>=1, r.get("transferidas"))
    # delegado == titular rejeitado
    rr=http(ADM,{"acao":"SalvarAusencia","inicio":ini,"fim":fim,"delegado":tit_nome,"ctx":sign(tit_email,tit_nome)})
    ck("delegado==titular rejeitado", rr.get("ok")=="N", rr.get("erro",""))
    time.sleep(2)
    # 2) nova pendencia roteia ao DELEGADO (ListarPendencias para delegado)
    d=http(ADM,{"acao":"ListarPendenciasAprovadorIndicado","nome_aprovador":deleg_nome,"ctx":sign("x@x",deleg_nome)})
    # note: guard('gestor') -> delegado precisa de perfil gestor para chamar. grant temp.
    if d.get("ok")!="S":
        http(ADM,{"acao":"SalvarPerfil","email":"regressao.iag182.deleg@teste.local","nome":deleg_nome,"chave_operador":"REG182D","perfis":["gestor"],"alias":deleg_nome,"ctx":sign(MASTER)}); time.sleep(2)
        d=http(ADM,{"acao":"ListarPendenciasAprovadorIndicado","nome_aprovador":deleg_nome,"ctx":sign("regressao.iag182.deleg@teste.local",deleg_nome)})
    pend=json.loads(d.get("pendentes_json") or "[]") if d.get("ok")=="S" else []
    ck("delegado ve a pendencia (ausencia ativa)", any(p.get("pacote")==pac for p in pend), "ok=%s n=%d"%(d.get("ok"),len(pend)))
    # titular NAO ve mais (redirecionado)
    dt=http(ADM,{"acao":"ListarPendenciasAprovadorIndicado","nome_aprovador":tit_nome,"ctx":sign(tit_email,tit_nome)})
    pt=json.loads(dt.get("pendentes_json") or "[]") if dt.get("ok")=="S" else []
    ck("titular ausente NAO ve a pendencia", not any(p.get("pacote")==pac for p in pt))
    # 3) cadeia mostra delegado por titular (ausencia)
    rc1=http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign(MASTER)})
    cad=json.loads(rc1.get("cadeia_json") or "[]")
    ck("cadeia: efetivo=delegado por ausencia", cad and cad[0]["aprovador"]==deleg_nome, cad[0]["aprovador"] if cad else "")
    ck("cadeia: nota 'delegado por'", cad and "delegado por" in cad[0].get("nota",""), cad[0].get("nota") if cad else "")
    # 4) AUTO-END: ausencia no passado -> volta ao titular
    ini2=(hoje-datetime.timedelta(days=10)).strftime("%Y-%m-%d"); fim2=(hoje-datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    http(ADM,{"acao":"SalvarAusencia","inicio":ini2,"fim":fim2,"delegado":deleg_nome,"ctx":sign(tit_email,tit_nome)}); time.sleep(2)
    dt2=http(ADM,{"acao":"ListarPendenciasAprovadorIndicado","nome_aprovador":tit_nome,"ctx":sign(tit_email,tit_nome)})
    pt2=json.loads(dt2.get("pendentes_json") or "[]") if dt2.get("ok")=="S" else []
    ck("auto-end: fila volta ao titular (fora do periodo)", any(p.get("pacote")==pac for p in pt2), "n=%d"%len(pt2))
    # 5) listar ausencia + cancelar
    la=http(ADM,{"acao":"ListarAusencia","ctx":sign(tit_email,tit_nome)})
    ck("ListarAusencia ok, ativa=N (passado)", la.get("ok")=="S" and la.get("ativa")=="N", la.get("ativa"))
    ca=http(ADM,{"acao":"CancelarAusencia","ctx":sign(tit_email,tit_nome)})
    ck("CancelarAusencia ok", ca.get("ok")=="S", ca.get("erro",""))
finally:
    # limpar RC + eventos + ausencias + perfis temporarios
    try: tbl("TablesMaestro1",{"Chave":chave},"DELETE")
    except Exception as e: print("del rc",e)
    for k in ev:
        try: tbl("TablesMaestro21",{"Chave":k},"DELETE")
        except Exception: pass
    # remover eventos de ausencia e avisos de transferencia
    for q in ("AUSENCIA:"+tit_email,pac):
        for x in json.loads(tbl("TablesMaestro21/lista",{"Pesquisa":q,"Ativo":"1"})).get("root",[]):
            if str(x.get("Campo26"))==q and str(x.get("Campo27")) in ("Ausencia","AvisoAusenciaTransferida"):
                try: tbl("TablesMaestro21",{"Chave":str(x.get("Chave"))},"DELETE")
                except Exception: pass
    # revogar perfis temporarios
    for em,nm,op in ((tit_email,tit_nome,"REG182T"),("regressao.iag182.deleg@teste.local",deleg_nome,"REG182D")):
        try: http(ADM,{"acao":"SalvarPerfil","email":em,"nome":nm,"chave_operador":op,"perfis":[],"ativo":"N","ctx":sign(MASTER)})
        except Exception: pass
    # limpar perfil events
    for em in (tit_email,"regressao.iag182.deleg@teste.local"):
        for x in json.loads(tbl("TablesMaestro21/lista",{"Pesquisa":"PERFIL:"+em,"Ativo":"1"})).get("root",[]):
            if str(x.get("Campo26"))=="PERFIL:"+em:
                try: tbl("TablesMaestro21",{"Chave":str(x.get("Chave"))},"DELETE")
                except Exception: pass

fail=[r for r in RES if not r[1]]
print("\n== IAG-182 E2E: %d/%d PASS ==" % (len(RES)-len(fail),len(RES)))
sys.exit(1 if fail else 0)
