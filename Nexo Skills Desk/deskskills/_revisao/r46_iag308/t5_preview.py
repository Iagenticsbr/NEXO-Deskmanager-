# -*- coding: utf-8 -*-
"""Previas locais da IAG-308 (Edge headless, dados simulados).
  python t5_preview.py kanban|lista|regras|requisitante [largura]  -> out/prev_<tela>_<largura>.png"""
import json, os, re, subprocess, sys
from _base import live, OUT
import front_8531_v3, front_8545_v4, cfg_8534

tela = sys.argv[1]
larg = int(sys.argv[2]) if len(sys.argv) > 2 else 1366


def rfq(code, st, item, pend="N", vence=""):
    return {"chave": "1", "rfq": code, "rc": code.replace("RFQ", "RC"), "item": item, "qtd": "1", "valor": "1000", "status": "Aprovado", "solicitante": "gustavo mattioli",
            "urgencia": "media", "convidados": 2, "respondidos": 2, "propostas": 2, "oc": "", "oc_status": "", "categoria": "TI e Tecnologia", "status_detalhado": st,
            "data_criacao_rfq": "2026-12-01 10:00:00", "dias_aberto": 3, "criticidade": "Media", "criticidade_nivel": 1, "fornecedores_cotados": 2, "aberta": st != "fechada",
            "rodada": 1, "grupo": code, "rodadas_total": 1, "parecer_pendente": pend, "parecer_vence_em": vence}


if tela in ("kanban", "lista"):
    h = front_8531_v3.upgrade_dossie(front_8531_v3.patch_status(live("8531", "PARSE_Page_Html")))
    rf = [rfq("RFQ-TESTE3077B64207F-01", "em revisao tecnica", "(TESTE) Monitor 27 polegadas", "S", "2026-12-02"),
          rfq("RFQ-B187FB0D15BA42FC-01", "em revisao tecnica", "(TESTE)Notebook administrativo", "S", "2026-12-04"),
          rfq("RFQ-TESTE307EFF8F6BE-01", "propostas preenchidas", "(TESTE) Monitor 27 (devolvido)"),
          rfq("RFQ-AAA-01", "convites enviados", "Cadeira ergonomica"), rfq("RFQ-BBB-01", "em selecao", "Licenca Office")]
    resp = {"Listar": {"ok": "S", "dados_json": json.dumps({"rfqs": rf, "kpis": {"abertas": 5, "itens_criticos": 0, "prazo_medio_dias": 3, "total": 5},
                                                             "rcs_sem_rfq": [], "templates": [], "config": {}, "contas_email": []})}}
    depois = "try{localStorage.setItem('r59_vista','%s')}catch(e){};try{setVista('%s')}catch(e){};var b=document.querySelector('[onclick*=\"%s\"]');if(b)b.click()" % (tela, tela, tela)
    view = ""
elif tela == "regras":
    h = cfg_8534.patch_html(live("8534", "PARSE_Page_Html"))
    resp = {"CarregarConfigRFQ": {"ok": "S", "cfg_json": json.dumps({"Campo26": "RC_SMTP", "Campo1": "7"}), "contas_email": ["RC_SMTP"], "parecer_mostrar_precos": "N"}}
    depois = "var s=document.getElementById('s-rfq');if(s)s.scrollIntoView()"
    view = ""
else:
    h = front_8545_v4.upgrade(live("8545", "PARSE_Page_Html"))
    props = [{"chave": "1", "fornecedor": "[TESTE] Fornecedor Alfa IAG-307", "preco": "", "preco_oculto": True, "prazo": "5", "condicao": "28 dias", "status": "Enviada", "moeda": "", "anexos": []},
             {"chave": "2", "fornecedor": "[TESTE] Fornecedor Beta IAG-307", "preco": "", "preco_oculto": True, "prazo": "15", "condicao": "28 dias", "status": "Enviada", "moeda": "", "anexos": []}]
    det = {"rfq": {"rfq": "RFQ-TESTE308-01", "rc": "RC-TESTE308-01", "item": "(TESTE) Teclado", "qtd": "1", "unidade": "UN", "categoria": "TI e Tecnologia"},
           "parecer": {"ciclo": 1, "status": "pendente", "solicitado_em": "2026-12-02 19:00:00", "solicitado_por": "gustavo mattioli", "mensagem": "Avalie a parte tecnica",
                       "geral": "", "forn": {}, "resultado": "", "devolvido_em": "", "prazo_dias": 3, "vence_em": "2026-12-07", "atrasado": False, "lembretes": 0, "mostrar_precos": "N"},
           "propostas": props, "anexos": [], "historico": []}
    lista = {"pareceres": [{"rfq": "RFQ-TESTE308-01", "item": "(TESTE) Teclado", "status": "pendente", "solicitado_por": "gustavo mattioli", "solicitado_em": "2026-12-02 19:00:00", "vence_em": "2026-12-07"}], "pendentes": 1}
    resp = {"__lista": lista, "__det": det}
    depois = ""
    view = "window.NX_VIEW='parecer';"
h = re.sub(r"\{\{[^}]*\}\}", "", h)
if tela == "requisitante":
    fake = ("window.fetch=function(u,o){var p={};try{p=JSON.parse(o.body)}catch(e){}var R=%s;var r=p.acao==='ParecerTecnico'?{ok:'S',dados_json:JSON.stringify(p.op==='listar'?R.__lista:R.__det)}:{ok:'S'};"
            "return Promise.resolve({ok:true,json:function(){return Promise.resolve(r)},text:function(){return Promise.resolve(JSON.stringify(r))}})};") % json.dumps(resp)
else:
    fake = ("window.fetch=function(u,o){var p={};try{p=JSON.parse(o.body)}catch(e){}var R=%s;var r=R[p.acao]||{ok:'N',erro:'(previa)'};"
            "return Promise.resolve({ok:true,json:function(){return Promise.resolve(r)},text:function(){return Promise.resolve(JSON.stringify(r))}})};") % json.dumps(resp)
mock = "<script>window.NX_CTX={nome:'gustavo mattioli',email:'g@x',ctx:'x.y',perfis:['master']};" + view + fake + "</script>"
h = h.replace("<head>", "<head>" + mock, 1)
if depois:
    h = h.replace("</body>", "<script>window.addEventListener('load',function(){setTimeout(function(){" + depois + "},900)})</script></body>")
arq = os.path.join(OUT, "prev.html")
open(arq, "w", encoding="utf-8").write(h)
png = os.path.join(OUT, "prev_%s_%d.png" % (tela, larg))
moldura = os.path.join(OUT, "prev_frame.html")
open(moldura, "w", encoding="utf-8").write('<html><body style="margin:0"><iframe src="prev.html" style="border:0;width:%dpx;height:1500px"></iframe></body></html>' % larg)
edge = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
alvo = moldura if larg < 600 else arq
subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=8000", "--window-size=%d,1500" % max(larg, 800 if larg < 600 else larg),
                "--screenshot=" + png, "file:///" + alvo.replace("\\", "/")], capture_output=True, text=True, timeout=120)
print("screenshot:", png, os.path.exists(png))
