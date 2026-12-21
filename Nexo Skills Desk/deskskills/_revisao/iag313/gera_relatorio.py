# -*- coding: utf-8 -*-
"""IAG-313: gera o relatorio em PDF da regressao Fase 1 (HTML -> PDF pelo Chrome, so local, nada vai ao Desk).
Saida: Relatorio IAG-313 - Regressao Fase 1.pdf (nesta pasta). Sem nomes de pessoas."""
import os, base64
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
PDFD = os.path.join(os.path.dirname(AQUI), "rfq-pdf")
SAIDA = os.path.join(AQUI, "Relatorio IAG-313 - Regressao Fase 1.pdf")


def img(caminho, legenda, largura="100%"):
    b = base64.b64encode(open(caminho, "rb").read()).decode()
    return ('<figure style="margin:0;width:%s"><img src="data:image/png;base64,%s" style="width:100%%;border:1px solid #DDE3EF;border-radius:6px">'
            '<figcaption>%s</figcaption></figure>' % (largura, b, legenda))


from PIL import Image
def recorta(origem, destino, y0, y1):
    im = Image.open(origem).convert("RGB")
    im.crop((0, y0, im.width, min(y1, im.height))).save(destino)
    return destino
ANTES = recorta(os.path.join(AQUI, "_pdf_r2_p1.png"), os.path.join(AQUI, "_rec_antes.png"), 330, 803)
DEPOIS = recorta(os.path.join(PDFD, "teste_fix", "report_live-rodada2_p1.png"), os.path.join(AQUI, "_rec_depois.png"), 330, 930)
BOTAO = os.path.join(PDFD, "midia_notif", "print botao notificar no cartao da OC.png")

PASSOS = [
    ("1", "Abrir RC pela tela \"Nova requisição\"", "OK", "RC criada com status Aberto; e-mail de criação chegou."),
    ("2", "Aprovar a RC", "OK", "Status Aprovado. O Nexo pediu o código enviado por e-mail e aceitou (trava de segurança funcionando); e-mail de aprovação chegou."),
    ("3", "Gerar a cotação (RFQ)", "OK", "A cotação é criada sozinha na aprovação, junto com o snapshot da configuração."),
    ("4", "Convidar 3 fornecedores", "OK", "3 convites com link próprio, 3 e-mails recebidos, trilha de envio registrada."),
    ("5", "Propostas pelo portal do fornecedor", "OK", "Fornecedores A e B responderam; A atualizou o preço pelo portal (mesma proposta, preço anterior guardado em histórico); C ficou sem responder."),
    ("6", "Parecer técnico do requisitante", "OK", "Pedido gravado com prazo e e-mail recebido; parecer devolvido como Aprovado, com comentário."),
    ("7", "Negociar por e-mail com todos", "OK", "3 e-mails enviados e 3 registros na trilha. O botão atende todos os convidados, inclusive quem não respondeu."),
    ("8", "Abrir a 2ª rodada", "OK", "Rodada 2 criada vazia, rodada 1 guardada no histórico; A e B convidados; A respondeu com preço menor."),
    ("9", "Mapa, seleção e aprovação", "OK", "Mapa marcou melhor preço e melhor prazo. Vencedor A: R$ 9.200 x 2 = R$ 18.400. Aprovado sem regra de alçada (o hmg não tem faixas) e a OC foi gerada na aprovação."),
    ("10", "Report da cotação em PDF (IAG-318)", "Falhou, corrigido", "Vencedora \"ainda não escolhida\" com a OC gerada (sem saving); parecer de rodada anterior não aparecia; cabeçalho da tabela de rodadas quebrava palavras. Corrigido e publicado no hmg."),
    ("11", "OC e envio ao ERP", "OK", "\"Enviar ao ERP\" respondeu \"Aguardando integração ERP\": o hmg não tem endpoint de ERP configurado, então nada sai para fora. Não existe tela para o PDF da OC."),
    ("12", "Notificar vencedores e perdedores", "Falhou, corrigido", "O botão só aparecia antes da OC existir; como a aprovação já gera a OC, os perdedores nunca eram avisados. Botão agora também aparece no cartão da OC. Conferido: aviso registrado como ENVIADO para A e B e e-mail recebido."),
    ("13", "Limpeza dos dados de teste", "OK", "51 registros apagados (Tables e usuários dos fornecedores de teste), com cópia antes. A busca seguinte não encontrou nada."),
]

cor = {"OK": "#009B3A", "Falhou, corrigido": "#B9770E"}
linhas = "".join(
    '<tr><td class="c">%s</td><td>%s</td><td class="c" style="color:%s;font-weight:700">%s</td><td>%s</td></tr>' % (n, t, cor[s], s, o)
    for n, t, s, o in PASSOS)

HTML = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><style>
@page{size:A4;margin:16mm 14mm 16mm 14mm}
*{box-sizing:border-box}
body{font-family:"Segoe UI",Arial,sans-serif;color:#060E28;font-size:10.2pt;line-height:1.42;margin:0}
.topo{height:5px;background:#0237FF;margin:0 0 14px}
h1{font-size:21pt;margin:6px 0 2px}
.sub{color:#4A5565;margin:0 0 14px}
h2{font-size:13pt;margin:20px 0 6px;padding-bottom:3px;border-bottom:2px solid #0237FF;break-after:avoid}
h3{font-size:10.5pt;margin:12px 0 3px;break-after:avoid}
p{margin:4px 0}
ul{margin:4px 0 4px 18px;padding:0}li{margin:2px 0}
table{width:100%;border-collapse:collapse;font-size:9.2pt;margin:6px 0}
th{background:#EEF2FB;text-align:left;padding:5px 6px;border:1px solid #DDE3EF}
td{padding:5px 6px;border:1px solid #DDE3EF;vertical-align:top}
td.c{text-align:center;white-space:nowrap}
tr{break-inside:avoid}
.cards{display:flex;gap:8px;margin:8px 0}
.card{flex:1;background:#EEF2FB;border-radius:8px;padding:8px 10px}
.card b{display:block;font-size:17pt}
.card span{color:#4A5565;font-size:8.8pt}
figure{break-inside:avoid}
figcaption{font-size:8.6pt;color:#4A5565;margin-top:3px}
.duas{display:flex;gap:10px;margin:8px 0;break-inside:avoid}
.aviso{background:#FFF8E6;border-left:4px solid #B9770E;padding:7px 10px;margin:8px 0;break-inside:avoid}
.rodape{margin-top:18px;color:#8B96A8;font-size:8.5pt;border-top:1px solid #DDE3EF;padding-top:6px}
</style></head><body>
<div class="topo"></div>
<h1>Regressão Fase 1 no hmg</h1>
<p class="sub">IAG-313 &nbsp;|&nbsp; 08/12/2026 &nbsp;|&nbsp; ambiente de homologação (iagenticshmg) &nbsp;|&nbsp; Nexo, módulo de cotações (RFQ)</p>

<h2>Resumo</h2>
<p>A regressão percorreu o fluxo completo de compras no hmg, da requisição até a ordem de compra e o aviso aos fornecedores, passo a passo pela tela do Nexo. Dos 13 passos, 11 passaram de primeira e 2 falharam. As duas falhas foram corrigidas e publicadas no hmg na mesma task, e o fluxo foi conferido de novo depois da correção.</p>
<div class="cards">
<div class="card"><b>13</b><span>passos testados</span></div>
<div class="card"><b style="color:#009B3A">11</b><span>passaram de primeira</span></div>
<div class="card"><b style="color:#B9770E">2</b><span>falharam e foram corrigidos</span></div>
<div class="card"><b>0</b><span>dados de teste restantes no hmg</span></div>
</div>

<h2>Como foi feito</h2>
<ul>
<li><b>Dados de teste:</b> tudo foi criado com o rótulo [TESTE REG] IAG313 e apagado no final, com cópia de segurança antes.</li>
<li><b>Fornecedores de teste:</b> três fornecedores com e-mails de uma caixa interna (endereço com "+"), então todos os e-mails de convite, negociação e resultado chegaram numa caixa só.</li>
<li><b>ERP:</b> o hmg não tem endpoint de ERP configurado. O envio ao ERP só marca a OC como "Aguardando integração ERP" e não chama nenhum sistema externo.</li>
<li><b>E-mail:</b> o hmg tem uma conta SMTP configurada, então convites e negociações são enviados de verdade.</li>
<li><b>Configurações gerais</b> (aprovação do gestor e faixas de alçada) não foram alteradas.</li>
</ul>

<h2>Por que a regressão foi manual</h2>
<p>Antes foram feitas duas tentativas com o teste automático que já existia, e nenhuma serviu para validar o fluxo:</p>
<ul>
<li><b>1ª tentativa, 4 de 19 passos:</b> inválida. A chave de API usada não enxergava as Tables pela API, então a RC de teste nem foi gravada e tudo falhou em cascata.</li>
<li><b>2ª tentativa, com acesso às Tables, 1 de 11 passos:</b> bloqueada por uma segurança nova do Nexo. As ações que gravam (41, no total: 4 na cotação, 16 nas operações e 21 na central) agora pedem um código enviado por e-mail, e o teste automático não consegue digitar o código.</li>
</ul>
<div class="aviso">A segurança não foi contornada. Como o teste automático deve passar por ela é uma decisão do time e fica como próxima task. O fato de o Nexo pedir o código na aprovação da RC também foi conferido como parte da regressão.</div>

<h2>Resultado passo a passo</h2>
<table><tr><th style="width:4%">#</th><th style="width:26%">Passo</th><th style="width:13%">Resultado</th><th>O que foi conferido</th></tr>__LINHAS__</table>

<h2>Falhas encontradas e correções</h2>
<h3>1. PDF da cotação (IAG-318)</h3>
<ul>
<li><b>Vencedora:</b> o PDF mostrava "ainda não escolhida" mesmo com vencedor e OC, e por isso não mostrava o saving. Agora usa o fornecedor e o valor da OC: vencedora Forn A, valor final R$ 18.400 e saving de R$ 1.600 (8%).</li>
<li><b>Parecer técnico:</b> dizia que não foi solicitado, porque o PDF só procurava na rodada atual. Agora procura também nas rodadas anteriores e mostra de qual rodada é.</li>
<li><b>Tabela de rodadas:</b> os títulos quebravam no meio da palavra e a rodada antiga aparecia como "Em andamento". Agora os títulos são curtos e a rodada antiga aparece como "Guardada no histórico".</li>
</ul>
<div style="width:86%;margin:6px auto">__ANTES__</div><div style="width:86%;margin:10px auto">__DEPOIS__</div>
<h3>2. Aviso aos fornecedores (vencedores e perdedores)</h3>
<p>O botão só aparecia antes da OC existir. Como a aprovação sem alçada já gera a OC na hora, o botão nunca aparecia e o fornecedor que perdeu não era avisado. O botão passou a aparecer no cartão da OC (aba Seleção e OC), usando a mesma função de antes, que avisa cada fornecedor uma única vez.</p>
<div style="width:78%;margin:6px auto">__BOTAO__</div>

<h2>Observações que não bloqueiam</h2>
<ul>
<li>O botão do e-mail de parecer técnico abre só o Desk, e não a tela do parecer.</li>
<li>O assunto do e-mail de negociação chega com a etiqueta [rfq-...] repetida duas vezes.</li>
<li>O remetente dos e-mails do hmg aparece com o nome da conta de teste.</li>
<li>O centro de custo da RC vem como "TI - 0001 [EXEMPLO]" (cadastro de exemplo do hmg).</li>
<li>O botão "Abrir nova rodada" fica na aba Mapa comparativo, e não na aba Negociação.</li>
<li>O botão "Negociar por e-mail com todos" também envia para quem não respondeu.</li>
</ul>

<h2>Não testado e pendências</h2>
<ul>
<li><b>PDF da OC:</b> a ação existe no servidor, mas nenhuma tela chama. Não há como testar pela tela.</li>
<li><b>Teste automático:</b> definir como ele passa pela confirmação por código (nova task, decisão do time).</li>
<li><b>Envio do PDF da cotação por e-mail:</b> continua pendente na IAG-318.</li>
<li><b>Produção:</b> nada disso foi levado para produção. As correções estão só no hmg e dependem de aprovação.</li>
</ul>

<h2>Entregas desta task</h2>
<ul>
<li>Correção do botão de aviso e correções do PDF, publicadas no hmg (Maestro 8531), com cópia de segurança antes de cada publicação.</li>
<li>Relatório passo a passo, changelog, prints e vídeos na pasta da task, no git.</li>
<li>Scripts de apoio para repetir a regressão, varrer e limpar resíduos e conferir a segurança por código.</li>
</ul>
<div class="rodape">IAgentics | Nexo &nbsp;-&nbsp; Relatório da IAG-313 &nbsp;-&nbsp; 08/12/2026</div>
</body></html>"""

HTML = (HTML.replace("__LINHAS__", linhas)
        .replace("__ANTES__", img(ANTES, "Antes: \"Vencedora: ainda não escolhida\", sem saving, tabela de rodadas quebrada e \"parecer não solicitado\".", "100%"))
        .replace("__DEPOIS__", img(DEPOIS, "Depois: vencedora pela OC, saving de R$ 1.600, rodadas legíveis e parecer da Rodada 1.", "100%"))
        .replace("__BOTAO__", img(BOTAO, "Cartão \"Resultado para os fornecedores\" embaixo da OC já gerada.")))
open(os.path.join(AQUI, "_relatorio.html"), "w", encoding="utf-8").write(HTML)

with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    try:
        pg = br.new_page()
        pg.set_content(HTML, wait_until="load")
        pg.pdf(path=SAIDA, format="A4", print_background=True, margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"},
               display_header_footer=True, header_template="<span></span>",
               footer_template='<div style="width:100%;font-size:8px;color:#8B96A8;text-align:right;padding-right:14mm">Página <span class="pageNumber"></span> de <span class="totalPages"></span></div>')
    finally:
        br.close()
print("ok", os.path.getsize(SAIDA) // 1024, "KB")
