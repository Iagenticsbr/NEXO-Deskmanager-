# -*- coding: utf-8 -*-
"""So leitura: mostra versoes das propostas e as linhas de um pacote multi-item."""
import sys, os, json
sys.argv = [sys.argv[0]]
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "teste_pdf.py"), encoding="utf-8").read()
pre = src.split("with sync_playwright() as p:")[0]
g = {"__file__": os.path.join(AQUI, "teste_pdf.py"), "__name__": "x"}
exec(pre, g)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    pg = br.new_page()
    pg.add_init_script(g["INIT"])
    pg.route("**/*.lambda-url.*/**", g["proxy"])
    pg.route("https://rfq.local/", lambda r, q: r.fulfill(status=200, body=g["html"], headers={"content-type": "text/html; charset=utf-8"}))
    pg.goto("https://rfq.local/")
    pg.wait_for_timeout(6000)
    r = pg.evaluate("""async()=>{var o={};for(const c of ['RFQ-TESTEE2E-1786129924','RFQ-4B92BC3119774040-01','RFQ-4B92BC3119774040-02','RFQ-TESTEPACK1786380-01']){
      var d=await api(W95,Object.assign({acao:'Dossie',chaveRFQ:c},nxQ()));if(d.ok!=='S'){o[c]=d.erro;continue}var D=JSON.parse(d.dossie_json);
      o[c]={item:D.rfq.item,valor:D.rfq.valor,qtd:D.rfq.qtd,props:D.propostas.map(function(p){return {f:p.fornecedor,preco:p.preco,neg:p.valor_negociado,st:p.status,versoes:p.versoes}}),rodadas:D.rodadas.map(function(x){return {r:x.rodada,rfq:x.rfq,pac:x.pacote,itens:x.itens}})}}return o}""")
    print(json.dumps(r, ensure_ascii=False, indent=1)[:6000])
    br.close()
