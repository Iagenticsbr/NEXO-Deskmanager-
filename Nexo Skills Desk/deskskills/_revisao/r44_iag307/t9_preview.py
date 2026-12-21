# -*- coding: utf-8 -*-
"""Previa local da tela de parecer (v2) com dados simulados: pega o PARSE_Page_Html vivo do 8545 (out/live), aplica a
v2 se preciso, injeta NX_CTX/NX_VIEW e um fetch simulado, e tira screenshot no Edge headless.
Uso: python t9_preview.py [largura] [ro]   -> out/preview_<largura>.png"""
import json, os, re, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "src"))
import front_8545  # noqa: E402

larg = int(sys.argv[1]) if len(sys.argv) > 1 else 1366
ro = len(sys.argv) > 2 and sys.argv[2] == "ro"
h = open(os.path.join(AQUI, "out", "live", "8545", "PARSE_Page_Html.txt"), encoding="utf-8").read()
if front_8545.MARCA2 not in h:
    h = front_8545.upgrade(h) if front_8545.MARCA in h else front_8545.patch(h)
h = re.sub(r"\{\{[^}]*\}\}", "", h)
det = {"rfq": {"rfq": "RFQ-B187FB0D15BA42FC-01", "rc": "RC-B187FB0D15BA42FC-01", "item": "(TESTE)Notebook para uso administrativo", "qtd": "1", "unidade": "UN", "categoria": "TI e Tecnologia"},
       "parecer": {"ciclo": 1, "status": "devolvido" if ro else "pendente", "solicitado_em": "2026-12-01 18:02:11", "solicitado_por": "gustavo mattioli",
                   "mensagem": "Avalie se o notebook atende ao padrao de TI (16 GB, SSD 512).", "geral": "Atende, mas o prazo de entrega e longo." if ro else "",
                   "forn": {"31580": {"comentario": "Configuracao ok."}} if ro else {}, "resultado": "aprovado_ressalvas" if ro else "", "devolvido_em": "2026-12-01 18:30:00"},
       "propostas": [{"chave": "31580", "fornecedor": "[TESTE] Fornecedor Alfa IAG-307", "preco": "4500.00", "prazo": "10", "condicao": "28 dias", "status": "Enviada", "moeda": "BRL",
                      "obs": "[TESTE] Proposta ficticia para testar o parecer tecnico do requisitante (IAG-307).", "anexos": [{"nome": "proposta-alfa.pdf", "url": "https://x/p.pdf"}]},
                     {"chave": "31590", "fornecedor": "[TESTE] Fornecedor Beta IAG-307", "preco": "4200.00", "prazo": "20", "condicao": "30/60 dias", "status": "Enviada", "moeda": "BRL", "obs": "", "anexos": []}],
       "anexos": [{"id": "PT-a-c1-31580-u1-laudo.pdf", "alvo": "31580", "nome": "Laudo tecnico Alfa.pdf", "url": "https://x/l.pdf"},
                  {"id": "PT-a-c1-GERAL-u2-espec.docx", "alvo": "GERAL", "nome": "Especificacao padrao TI.docx", "url": "https://x/e.docx"}],
       "historico": []}
lista = {"pareceres": [{"rfq": "RFQ-B187FB0D15BA42FC-01", "item": det["rfq"]["item"], "status": det["parecer"]["status"], "resultado": det["parecer"]["resultado"],
                        "solicitado_por": "gustavo mattioli", "solicitado_em": "2026-12-01 18:02:11", "devolvido_em": det["parecer"]["devolvido_em"] if ro else ""}], "pendentes": 0 if ro else 1}
mock = ("<script>window.NX_CTX={nome:'gustavo mattioli',email:'gustavo@x',ctx:'x.y',perfis:['solicitante']};window.NX_VIEW='parecer';"
        "window.fetch=function(u,o){var p={};try{p=JSON.parse(o.body)}catch(e){}var r={ok:'S'};"
        "if(p.op==='listar')r.dados_json=JSON.stringify(%s);else if(p.op==='abrir')r.dados_json=JSON.stringify(%s);"
        "return Promise.resolve({text:function(){return Promise.resolve(JSON.stringify(r))}})};</script>") % (json.dumps(lista), json.dumps(det))
h = h.replace("<head>", "<head>" + mock, 1)
arq = os.path.join(AQUI, "out", "preview.html")
open(arq, "w", encoding="utf-8").write(h)
png = os.path.join(AQUI, "out", "preview_%d%s.png" % (larg, "_ro" if ro else ""))
edge = next((p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p)), None)
assert edge, "Edge nao encontrado"
# o Edge headless tem largura minima de janela (~500 px): para telas estreitas, a previa roda num iframe da largura exata
moldura = os.path.join(AQUI, "out", "preview_frame.html")
open(moldura, "w", encoding="utf-8").write('<html><body style="margin:0;background:#ccc"><iframe src="preview.html" style="border:0;width:%dpx;height:2600px;background:#fff"></iframe></body></html>' % larg)
alvo_url = "file:///" + (moldura if larg < 600 else arq).replace("\\", "/")
r = subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=6000",
                    "--window-size=%d,2600" % max(larg, 800 if larg < 600 else larg), "--screenshot=" + png, alvo_url], capture_output=True, text=True, timeout=120)
print("screenshot:", png, os.path.exists(png), r.returncode, r.stderr[-300:])
