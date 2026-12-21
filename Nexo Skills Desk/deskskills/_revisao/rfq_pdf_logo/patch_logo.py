# -*- coding: utf-8 -*-
"""IAG-318 (continuacao): logo da IAgentics no cabecalho do PDF da cotacao (8531 PARSE_Page_Html, hmg).
Le live2/8531/PARSE_Page_Html.txt (versao publicada hoje) e grava novo2/PARSE_Page_Html.txt.
A logo (degrade azul -> roxo, nexo-desk/logo) e reduzida para 600 px e embutida em base64 no script do PDF.
So muda o cabecalho e o rodape do PDF; o resto do report e da pagina fica igual."""
import os, io, base64
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
LOGO = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\logo\WhatsApp Image 2026-12-04 at 13.02.00.jpeg"  # degrade (conferido pela cor dos pixels)
src = open(os.path.join(AQUI, "live2", "8531", "PARSE_Page_Html.txt"), encoding="utf-8").read()
assert "/* IAG-318: report da cotacao em PDF */" in src and "IAG-318-LOGO" not in src

im = Image.open(LOGO).convert("RGB")
w = 600
im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
b64 = ""
for q in (90, 89, 88, 91, 87):
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=q, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    if "print" not in b64.lower():  # a plataforma serve em BASE64 paginas que contem "print"
        break
else:
    raise SystemExit("nao achei qualidade sem 'print' no base64")
ALT_MM = round(40 * im.height / im.width, 2)
print("logo", im.size, "q", q, "base64", len(b64), "| altura no PDF %.2f mm" % ALT_MM)


def troca(a, b):
    global src
    assert src.count(a) == 1, ("ancora", src.count(a), a[:80])
    src = src.replace(a, b)


troca("""<script>/* IAG-318: report da cotacao em PDF */
(function(){
""", """<script>/* IAG-318: report da cotacao em PDF */
(function(){
var LOGO_IAG='data:image/jpeg;base64,%s';/* IAG-318-LOGO: logo IAgentics no cabecalho */
""" % b64)

troca(""" doc.setFillColor(AZ[0],AZ[1],AZ[2]);doc.rect(0,0,W,4,'F');
 doc.setFont('helvetica','bold');doc.setFontSize(17);doc.setTextColor(ESC[0],ESC[1],ESC[2]);doc.text('Report da cota\\u00e7\\u00e3o',M,15);
 doc.setFontSize(10.5);doc.text(t(multi&&rodAtual?rodAtual.pacote:(q.rfq||'')),W-M,15,{align:'right'});
""", """ doc.setFillColor(AZ[0],AZ[1],AZ[2]);doc.rect(0,0,W,4,'F');
 try{doc.addImage(LOGO_IAG,'JPEG',M,8,40,%s);}catch(e){}
 doc.setFont('helvetica','bold');doc.setFontSize(15);doc.setTextColor(ESC[0],ESC[1],ESC[2]);doc.text('Report da cota\\u00e7\\u00e3o',W-M,13,{align:'right'});
 doc.setFontSize(10);doc.text(t(multi&&rodAtual?rodAtual.pacote:(q.rfq||'')),W-M,19,{align:'right'});
""" % ALT_MM)

troca(""" doc.setFont('helvetica','normal');doc.setFontSize(8.5);doc.setTextColor(MUT[0],MUT[1],MUT[2]);
 doc.text(t('RC '+v(q.rc)+'  |  Status: '+v(q.status)+'  |  Rodada '+(D.rodada||1)+(rods.length>1?' de '+rods.length:'')+'  |  Gerado em '+z(ag.getDate())+'/'+z(ag.getMonth()+1)+'/'+ag.getFullYear()+' '+z(ag.getHours())+':'+z(ag.getMinutes())),M,21);
 y=28;
""", """ doc.setFont('helvetica','normal');doc.setFontSize(8.5);doc.setTextColor(MUT[0],MUT[1],MUT[2]);
 doc.text(t('RC '+v(q.rc)+'  |  Status: '+v(q.status)+'  |  Rodada '+(D.rodada||1)+(rods.length>1?' de '+rods.length:'')+'  |  Gerado em '+z(ag.getDate())+'/'+z(ag.getMonth()+1)+'/'+ag.getFullYear()+' '+z(ag.getHours())+':'+z(ag.getMinutes())),M,26);
 y=33;
""")

troca("""doc.text(t('Nexo - '+(q.rfq||'')),M,H-8);""", """doc.text(t('IAgentics | Nexo - '+(q.rfq||'')),M,H-8);""")

i = src.find("/* IAG-318: report da cotacao em PDF */")
bloco = src[i:src.find("</script>", i)]
assert "print" not in bloco.lower(), "palavra proibida no script novo"
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo2"), exist_ok=True)
open(os.path.join(AQUI, "novo2", "PARSE_Page_Html.txt"), "w", encoding="utf-8").write(src)
print("PARSE_Page_Html novo2:", len(src))
