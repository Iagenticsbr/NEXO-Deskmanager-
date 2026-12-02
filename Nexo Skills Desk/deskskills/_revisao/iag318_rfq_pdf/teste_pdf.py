# -*- coding: utf-8 -*-
"""Testa o botao do PDF com dados REAIS do hmg, sem publicar e sem gravar nada.
Serve o HTML novo (novo/PARSE_Page_Html.txt) localmente; as chamadas aos webhooks passam por um proxy que
so deixa passar acoes de leitura (Listar, Dossie, ParecerTecnico consultar). Qualquer outra acao e bloqueada.
Escolhe a RFQ com mais propostas/rodadas/eventos e uma simples, baixa o PDF de cada uma e renderiza.
uso: python teste_pdf.py [html] [pasta_saida]"""
import sys, os, json, glob, base64, hmac, hashlib, time, ssl, urllib.request, urllib.error
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "novo", "PARSE_Page_Html.txt")
SAIDA = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "teste"))
DESK = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills"
bk = sorted(glob.glob(os.path.join(DESK, "backups_desk", "iagenticshmg-*")))[-1]
SECRET = str({c["key"]: c["value"] for c in json.loads(json.load(open(glob.glob(os.path.join(bk, "maestros", "8533-*"))[0], encoding="utf-8"))["TMaestro"]["Fluxo"])["constants"]}["CST_NX_SECRET"])
EMAIL, NOME = "marcos.farinha@iagenticsbr.com", "Marcos Farinha"
part = base64.urlsafe_b64encode(json.dumps({"e": EMAIL, "n": NOME, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
INIT = "window.NX_CTX=" + json.dumps({"nome": NOME, "email": EMAIL, "op": "4", "perfis": ["master"], "ctx": part + "." + sig}) + ";"
LEITURA = {"Listar", "Dossie"}
html = open(HTML, encoding="utf-8").read()
os.makedirs(SAIDA, exist_ok=True)
CTX = ssl.create_default_context()
log = []


def proxy(route, req):
    try:
        body = json.loads(req.post_data or "{}")
    except Exception:
        body = {}
    ac = body.get("acao")
    if req.method == "POST" and not (ac in LEITURA or (ac == "ParecerTecnico" and body.get("op") == "consultar")):
        log.append("[bloqueado] %s %s" % (ac, body.get("op", "")))
        return route.fulfill(status=200, body=json.dumps({"ok": "N", "erro": "bloqueado no teste"}), headers={"content-type": "application/json", "access-control-allow-origin": "*"})
    try:
        r = urllib.request.Request(req.url, data=req.post_data_buffer, method=req.method, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(r, context=CTX, timeout=120) as x:
            b, st = x.read(), x.status
    except urllib.error.HTTPError as e:
        b, st = e.read(), e.code
    route.fulfill(status=st, body=b, headers={"content-type": "application/json", "access-control-allow-origin": "*"})


with sync_playwright() as p:
    try:
        br = p.chromium.launch(channel="chrome", headless=True)
    except Exception:
        br = p.chromium.launch(channel="msedge", headless=True)
    ctx = br.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: log.append("[pageerror] %s" % str(e)[:200]))
    pg.add_init_script(INIT)
    pg.route("**/*.lambda-url.*/**", proxy)
    pg.route("https://rfq.local/", lambda r, q: r.fulfill(status=200, body=html, headers={"content-type": "text/html; charset=utf-8"}))
    pg.goto("https://rfq.local/")
    pg.wait_for_timeout(8000)
    pg.on("console", lambda m: log.append("[console] " + m.text[:300]) if m.type == "error" else None)
    FIXAS = [("completa", "RFQ-TESTEE2E-1786129924"), ("simples", "RFQ-37DC65F6175B46D0-01"),
             ("multi-itens", "RFQ-4B92BC3119774040-01"), ("8-rodadas", "RFQ-R8-DD03911050AB49E7-01")]
    cand = None
    # escolhe RFQs: lista e avalia o dossie das primeiras
    if 0: cand = pg.evaluate("""async()=>{
      var d=await api(W95,Object.assign({acao:'Listar'},nxQ()));var L=[];
      try{L=JSON.parse(d.rfqs_json||d.dados_json||'[]')}catch(e){}
      if(!Array.isArray(L)){L=L.rfqs||L.lista||[]}
      var cods=L.map(function(x){return x.rfq||x.chaveRFQ||x.codigo}).filter(Boolean).slice(0,25),out=[];
      for(var i=0;i<cods.length;i++){var r=await api(W95,Object.assign({acao:'Dossie',chaveRFQ:cods[i]},nxQ()));if(r.ok!=='S')continue;var D=JSON.parse(r.dossie_json);
        out.push({rfq:cods[i],p:(D.propostas||[]).length,r:(D.rodadas||[]).length,t:(D.timeline||[]).length,v:(D.propostas||[]).some(function(x){return String(x.status).toLowerCase()==='vencedora'}),oc:!!D.oc});}
      return {keys:Object.keys(d),n:L.length,out:out};}""")
    for nome, cod in FIXAS:
        alvo = {"rfq": cod}
        pg.evaluate("r=>abrirDossie(r)", alvo["rfq"])
        pg.wait_for_function("typeof DOS!=='undefined'&&DOS&&DOS.rfq&&DOS.rfq.rfq===%s" % json.dumps(alvo["rfq"]), timeout=90000)
        pg.wait_for_timeout(3000)
        pg.screenshot(path=os.path.join(SAIDA, "dossie_%s.png" % nome))
        with pg.expect_download(timeout=90000) as dl:
            pg.click("#rep_rfq_btn")
        f = os.path.join(SAIDA, "report_%s.pdf" % nome)
        dl.value.save_as(f)
        log.append("[pdf %s] %s -> %s" % (nome, alvo["rfq"], dl.value.suggested_filename))
        pg.evaluate("fechar('ov_dossie')")
    br.close()
open(os.path.join(SAIDA, "_log.txt"), "w", encoding="utf-8").write("\n".join(log))
sys.path.insert(0, os.path.join(AQUI, "..", "painel-gestor"))
from render_pdf import render
for nome, _ in FIXAS:
    print(nome, "paginas:", render(os.path.join(SAIDA, "report_%s.pdf" % nome), os.path.join(SAIDA, "report_%s" % nome)))
print("\n".join(log))
