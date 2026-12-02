# -*- coding: utf-8 -*-
"""Previa local (Edge headless, dados simulados) das telas da IAG-309.
  python t5_preview.py dossie <pend|late|dev|novo> [largura]   -> 8531: bloco do parecer no dossie (+ linha do tempo aberta)
  python t5_preview.py selecao <pend|late|dev> [largura]       -> 8531: aba Selecao com o cartao do parecer
  python t5_preview.py requisitante <pend|late> [largura]      -> 8545: tela de parecer do requisitante
  python t5_preview.py fluxo [x] [largura]                     -> 8545: Aprovacao do gestor com o prazo padrao
Saida: out/prev_<tela>_<estado>_<largura>.png"""
import json, os, re, subprocess, sys
from _base import live, OUT
import front_8531_v2, front_8545_v3

tela = sys.argv[1]
estado = sys.argv[2] if len(sys.argv) > 2 else "pend"
larg = int(sys.argv[3]) if len(sys.argv) > 3 else 1366
RFQ = "RFQ-TESTE307EFF8F6BE-01"
props = [{"chave": "31591", "fornecedor": "[TESTE] Fornecedor Alfa IAG-307", "preco": "1890.00", "prazo": "7", "condicao": "28 dias", "status": "Enviada", "anexos": [], "chave_fornecedor": "31589",
          "versoes": [], "campos_extras": {}, "moeda": "BRL", "obs": "", "data": "2026-12-01 20:10:00"},
         {"chave": "31595", "fornecedor": "[TESTE] Fornecedor Beta IAG-307", "preco": "1650.00", "prazo": "21", "condicao": "28 dias", "status": "Enviada", "anexos": [], "chave_fornecedor": "31593",
          "versoes": [], "campos_extras": {}, "moeda": "BRL", "obs": "", "data": "2026-12-01 20:12:00"}]
tl = [{"tipo": "lembrete", "ciclo": 1, "quando": "2026-12-08 11:00:05", "por": "Rotina 08:00", "via": "simulado", "dias_atraso": 1, "vence_em": "2026-12-07"},
      {"tipo": "pedido", "ciclo": 1, "quando": "2026-12-02 14:05:43", "por": "gustavo mattioli", "prazo_dias": 3, "vence_em": "2026-12-07", "mensagem": "Avalie se o monitor atende ao padrao de TI"}]
cons = {"existe": True, "prazo_padrao": 3, "prazo_max": 30, "ciclo": 1, "status": "pendente", "solicitado_em": "2026-12-02 14:05:43", "solicitado_por": "gustavo mattioli",
        "requisitante_email": "gustavo.mattioli@iagenticsbr.com", "requisitante_nome": "gustavo mattioli", "mensagem": "Avalie se o monitor atende ao padrao de TI",
        "historico": [], "linha_do_tempo": tl, "prazo_dias": 3, "vence_em": "2026-12-07", "atrasado": False, "dias_atraso": 0, "lembretes": 0, "ultimo_lembrete": ""}
if estado == "late":
    cons.update({"atrasado": True, "dias_atraso": 2, "lembretes": 1})
if estado == "dev":
    cons.update({"status": "devolvido", "resultado": "aprovado_ressalvas", "resultado_txt": "Aprovado com ressalvas", "geral": "O Beta atende, mas o prazo de 21 dias e longo para a demanda.",
                 "forn": {"31591": {"fornecedor": "[TESTE] Fornecedor Alfa IAG-307", "comentario": "Atende a especificacao."}, "31595": {"fornecedor": "[TESTE] Fornecedor Beta IAG-307", "comentario": "Atende, prazo longo."}},
                 "devolvido_em": "2026-12-08 18:33:41", "anexos": [{"id": "x", "alvo": "31595", "nome": "laudo-beta.pdf", "url": "https://x/l.pdf"}],
                 "linha_do_tempo": [{"tipo": "devolvido", "ciclo": 1, "quando": "2026-12-08 18:33:41", "por": "gustavo mattioli", "resultado": "aprovado_ressalvas", "resultado_txt": "Aprovado com ressalvas", "no_prazo": False}] + tl})
if estado == "novo":
    cons = {"existe": False, "prazo_padrao": 3, "prazo_max": 30}
dossie = {"rfq": {"chave": "31586", "rfq": RFQ, "rc": "RC-TESTE307EFF8F6BE-01", "item": "(TESTE) Monitor 27 polegadas para parecer tecnico", "qtd": "1", "valor": "0.01",
                  "status": "Aprovado", "solicitante": "gustavo mattioli", "requisitante": "gustavo mattioli", "categoria": "TI e Tecnologia", "unidade": "UN"},
          "fornecedores": [{"chave": "31589", "nome": "[TESTE] Fornecedor Alfa IAG-307", "email": "a@teste.local", "status": "Respondido", "tipo": "mercado"},
                           {"chave": "31593", "nome": "[TESTE] Fornecedor Beta IAG-307", "email": "b@teste.local", "status": "Respondido", "tipo": "mercado"}],
          "propostas": props, "oc": None, "timeline": [], "rodada": 1, "rodada_vigente": 1, "rodadas": []}

if tela in ("dossie", "selecao"):
    h = front_8531_v2.upgrade(live("8531", "PARSE_Page_Html"))
    resp = {"Dossie": {"ok": "S", "dossie_json": json.dumps(dossie)}, "ParecerTecnico": {"ok": "S", "dados_json": json.dumps(cons)},
            "Listar": {"ok": "S", "dados_json": json.dumps({"rfqs": [], "kpis": {}, "rcs_sem_rfq": [], "templates": [], "config": {}, "contas_email": []})}}
    depois = ("abrirDossie(%s);setTimeout(function(){%s},900)" % (json.dumps(RFQ), "tab('oc')" if tela == "selecao" else
              "var d=document.querySelector('#d_parecer details');if(d)d.open=true"))
else:
    h = front_8545_v3.upgrade(live("8545", "PARSE_Page_Html"))
    det = {"rfq": {"rfq": RFQ, "rc": "RC-TESTE307EFF8F6BE-01", "item": dossie["rfq"]["item"], "qtd": "1", "unidade": "UN", "categoria": "TI e Tecnologia"},
           "parecer": {"ciclo": 1, "status": "pendente", "solicitado_em": cons.get("solicitado_em", ""), "solicitado_por": "gustavo mattioli", "mensagem": cons.get("mensagem", ""),
                       "geral": "", "forn": {}, "resultado": "", "devolvido_em": "", "prazo_dias": 3, "vence_em": "2026-12-07", "atrasado": estado == "late",
                       "dias_atraso": 2 if estado == "late" else 0, "lembretes": 1 if estado == "late" else 0},
           "propostas": props, "anexos": [], "historico": []}
    lista = {"pareceres": [{"rfq": RFQ, "item": dossie["rfq"]["item"], "status": "pendente", "solicitado_por": "gustavo mattioli", "solicitado_em": "2026-12-02 14:05:43",
                            "vence_em": "2026-12-07", "atrasado": estado == "late", "lembretes": 1}], "pendentes": 1}
    cfg = {"aprovacao_gestor": {"ativo": "N"}, "parecer_prazo_dias": {"valor": 3}}
    resp = {"ParecerTecnico": None, "LerConfigNexo": {"ok": "S", "config_json": json.dumps(cfg)}, "ListarPerfis": {"ok": "S", "perfis_json": "[]"}}
    depois = ""
h = re.sub(r"\{\{[^}]*\}\}", "", h)
if tela in ("dossie", "selecao"):
    fake = ("window.fetch=function(u,o){var p={};try{p=JSON.parse(o.body)}catch(e){}var R=%s;var r=R[p.acao]||{ok:'N',erro:'(previa)'};"
            "return Promise.resolve({text:function(){return Promise.resolve(JSON.stringify(r))}})};") % json.dumps(resp)
    view = ""
else:
    fake = ("window.fetch=function(u,o){var p={};try{p=JSON.parse(o.body)}catch(e){}var R=%s;var r;"
            "if(p.acao==='ParecerTecnico'){r={ok:'S',dados_json:JSON.stringify(p.op==='listar'?%s:%s)}}else{r=R[p.acao]||{ok:'S'}}"
            "return Promise.resolve({text:function(){return Promise.resolve(JSON.stringify(r))}})};") % (json.dumps(resp), json.dumps(lista), json.dumps(det))
    view = "window.NX_VIEW=%s;" % json.dumps("fluxo" if tela == "fluxo" else "parecer")
mock = "<script>window.NX_CTX={nome:'gustavo mattioli',email:'gustavo@x',ctx:'x.y',perfis:['master']};" + view + fake + "</script>"
h = h.replace("<head>", "<head>" + mock, 1)
if depois:
    h = h.replace("</body>", "<script>window.addEventListener('load',function(){setTimeout(function(){" + depois + "},700)})</script></body>")
arq = os.path.join(OUT, "prev.html")
open(arq, "w", encoding="utf-8").write(h)
png = os.path.join(OUT, "prev_%s_%s_%d.png" % (tela, estado, larg))
moldura = os.path.join(OUT, "prev_frame.html")
open(moldura, "w", encoding="utf-8").write('<html><body style="margin:0;background:#ccc"><iframe src="prev.html" style="border:0;width:%dpx;height:2000px;background:#fff"></iframe></body></html>' % larg)
edge = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
alvo = moldura if larg < 600 else arq
r = subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=8000", "--window-size=%d,2000" % max(larg, 800 if larg < 600 else larg),
                    "--screenshot=" + png, "file:///" + alvo.replace("\\", "/")], capture_output=True, text=True, timeout=120)
print("screenshot:", png, os.path.exists(png))
