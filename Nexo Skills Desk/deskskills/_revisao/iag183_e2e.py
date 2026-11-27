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

sa_email="regressao.iag183.sa@teste.local"; sa_nome="Super Reg183"
# grant superaprovador
http(ADM,{"acao":"SalvarPerfil","email":sa_email,"nome":sa_nome,"chave_operador":"REG183S","perfis":["superaprovador"],"alias":sa_nome,"ctx":sign(MASTER)})
time.sleep(2)

sfx=hex(int(time.time()))[2:].upper()[:8]
pac="PAC-REG183"+sfx; rc="RC-REG183"+sfx+"-01"
sol_email="regressao.iag183.sol@teste.local"
velha=(datetime.date.today()-datetime.timedelta(days=10)).strftime("%Y-%m-%d")+" 10:00:00"
row={"Chave":"","Campo26":rc,"Campo27":"[TESTE REG] Servidor rack","Campo28":"1","Campo29":"alta","Campo30":"5000.00",
     "Campo31":"TI-100","Campo32":"Solicitante Reg183","Campo33":"Aguardando Aprovador Indicado",
     "Campo34":velha,"Campo37":"TI","Campo48":"[TESTE REG]","Campo51":sol_email,"Campo52":pac}
chave=tbl("TablesMaestro1",{"TTableMaestro":row},"PUT").strip().strip('"')
ev=[]
def put_ev(acao,autor,det=None,quando=None):
    k=tbl("TablesMaestro21",{"TTableMaestro":{"Chave":"","Campo26":pac,"Campo27":acao,"Campo28":autor,
        "Campo29":quando or time.strftime("%Y-%m-%d %H:%M:%S"),"Campo30":"","Campo31":json.dumps(det or {},ensure_ascii=False)}},"PUT").strip().strip('"'); ev.append(k); return k

RES=[]
def ck(n,c,x=""):
    RES.append((n,bool(c),x)); print(("[PASS] " if c else "[FAIL] ")+n+(" :: "+str(x) if x else ""))

try:
    put_ev("AprovadorIndicadoPendente","Aprovador Sumido Reg183",quando=velha)
    time.sleep(2)
    # perfil validos inclui superaprovador?
    lp=http(ADM,{"acao":"ListarPerfis","ctx":sign(MASTER)})
    perfis_sa=[p for p in json.loads(lp.get("perfis_json") or "[]") if p.get("email")==sa_email]
    ck("SalvarPerfil aceitou superaprovador (VALIDOS)", perfis_sa and "superaprovador" in perfis_sa[0].get("perfis",[]), perfis_sa[0].get("perfis") if perfis_sa else "")
    # listar travadas (superaprovador)
    r=http(ADM,{"acao":"ListarRCsTravadas","ctx":sign(sa_email,sa_nome)})
    ck("ListarRCsTravadas ok (superaprovador)", r.get("ok")=="S", r.get("erro",""))
    trav=json.loads(r.get("travadas_json") or "[]") if r.get("ok")=="S" else []
    minha=next((t for t in trav if t.get("pacote")==pac),None)
    ck("RC parada aparece como travada", minha is not None, "motivos=%s"%(minha.get("motivos") if minha else None))
    ck("x_dias padrao=3", str(r.get("x_dias"))=="3", r.get("x_dias"))
    # nao-superaprovador negado
    ck("nao-superaprovador NEGADO", http(ADM,{"acao":"ListarRCsTravadas","ctx":sign("qualquer.reg183@teste.local","X")}).get("ok")=="N")
    ck("master tambem acessa (ListarRCsTravadas)", http(ADM,{"acao":"ListarRCsTravadas","ctx":sign(MASTER)}).get("ok")=="S")
    # justificativa obrigatoria
    nj=http(ADM,{"acao":"DestravarRC","rc_pacote":pac,"decisao":"aprovar","justificativa":"","ctx":sign(sa_email,sa_nome)})
    ck("justificativa obrigatoria", nj.get("ok")=="N", nj.get("erro",""))
    # nao aprova a propria demanda (sa == solicitante)
    http(ADM,{"acao":"SalvarPerfil","email":sol_email,"nome":"Solicitante Reg183","chave_operador":"REG183X","perfis":["superaprovador"],"alias":"Solicitante Reg183","ctx":sign(MASTER)}); time.sleep(2)
    pp=http(ADM,{"acao":"DestravarRC","rc_pacote":pac,"decisao":"aprovar","justificativa":"tentando propria","ctx":sign(sol_email,"Solicitante Reg183")})
    ck("nao aprova a propria demanda", pp.get("ok")=="N", pp.get("erro",""))
    # aprovar com justificativa
    ap=http(ADM,{"acao":"DestravarRC","rc_pacote":pac,"decisao":"aprovar","justificativa":"Aprovador sumiu, prazo estourado","ctx":sign(sa_email,sa_nome)})
    ck("DestravarRC aprovar ok", ap.get("ok")=="S", ap.get("erro",""))
    time.sleep(2)
    # banco: status Aberto
    rows=[x for x in json.loads(tbl("TablesMaestro1/lista",{"Pesquisa":pac,"Ativo":"1"})).get("root",[]) if str(x.get("Campo52"))==pac]
    ck("banco: status=Aberto apos aprovar", rows and str(rows[0].get("Campo33"))=="Aberto", rows[0].get("Campo33") if rows else "")
    # trilha: RCDestravada + AvisoSuperaprovador
    evs=[x for x in json.loads(tbl("TablesMaestro21/lista",{"Pesquisa":pac,"Ativo":"1"})).get("root",[]) if str(x.get("Campo26"))==pac]
    for e in evs:
        if str(e.get("Campo27")) in ("RCDestravada","AvisoSuperaprovador","AprovadorIndicadoPendente"): ev.append(str(e.get("Chave")))
    ck("evento RCDestravada registrado", any(str(e.get("Campo27"))=="RCDestravada" for e in evs))
    ck("aviso ao aprovador original registrado", any(str(e.get("Campo27"))=="AvisoSuperaprovador" for e in evs))
    ck("notificacao via trilha (sem SMTP)", ap.get("notificacao") in ("trilha","email"), ap.get("notificacao"))
    # cadeia mostra 'aprovado por superaprovador'
    rc1=http(ADM,{"acao":"CadeiaAprovacaoRC","rc_pacote":pac,"ctx":sign(MASTER)})
    cad=json.loads(rc1.get("cadeia_json") or "[]")
    ck("cadeia: destaque aprovado por superaprovador", cad and "superaprovador" in (cad[0].get("nota","")) and cad[0]["status"]=="aprovado", (cad[0].get("nota")+" / "+cad[0]["status"]) if cad else "")
finally:
    try: tbl("TablesMaestro1",{"Chave":chave},"DELETE")
    except Exception as e: print("del rc",e)
    for x in json.loads(tbl("TablesMaestro1/lista",{"Pesquisa":pac,"Ativo":"1"})).get("root",[]):
        if str(x.get("Campo52"))==pac:
            try: tbl("TablesMaestro1",{"Chave":str(x.get("Chave"))},"DELETE")
            except Exception: pass
    for k in set(ev):
        try: tbl("TablesMaestro21",{"Chave":k},"DELETE")
        except Exception: pass
    for x in json.loads(tbl("TablesMaestro21/lista",{"Pesquisa":pac,"Ativo":"1"})).get("root",[]):
        if str(x.get("Campo26"))==pac:
            try: tbl("TablesMaestro21",{"Chave":str(x.get("Chave"))},"DELETE")
            except Exception: pass
    for em,nm,op in ((sa_email,sa_nome,"REG183S"),(sol_email,"Solicitante Reg183","REG183X")):
        try: http(ADM,{"acao":"SalvarPerfil","email":em,"nome":nm,"chave_operador":op,"perfis":[],"ativo":"N","ctx":sign(MASTER)})
        except Exception: pass
    for em in (sa_email,sol_email):
        for x in json.loads(tbl("TablesMaestro21/lista",{"Pesquisa":"PERFIL:"+em,"Ativo":"1"})).get("root",[]):
            if str(x.get("Campo26"))=="PERFIL:"+em:
                try: tbl("TablesMaestro21",{"Chave":str(x.get("Chave"))},"DELETE")
                except Exception: pass

fail=[r for r in RES if not r[1]]
print("\n== IAG-183 E2E: %d/%d PASS ==" % (len(RES)-len(fail),len(RES)))
sys.exit(1 if fail else 0)
