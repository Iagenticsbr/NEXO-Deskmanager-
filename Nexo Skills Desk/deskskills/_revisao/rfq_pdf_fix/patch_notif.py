# -*- coding: utf-8 -*-
"""IAG-313 (falha da regressão): botão "Notificar vencedores e perdedores" também depois que a OC é gerada.
Hoje a caixa com o botão só é desenhada na tela de seleção (sem OC); como a aprovação sem alçada já gera a OC,
o botão nunca aparece. Acrescenta um <script> no fim do 8531 PARSE_Page_Html que embrulha o renderOC e, quando
há OC, coloca no cartão da OC o mesmo botão (função existente nxNotificarResultado, idempotente no servidor).
Nada existente muda. Lê live4/8531/PARSE_Page_Html.txt e grava novo4/PARSE_Page_Html.txt."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "live4", "8531", "PARSE_Page_Html.txt"), encoding="utf-8").read()
assert "IAG-313-NOTIF" not in src
assert src.count("async function nxNotificarResultado(btn)") == 1 and src.count("function renderOC(){") == 1

JS = """<script>/* IAG-313-NOTIF: botao de notificar vencedores e perdedores tambem com a OC ja gerada */
(function(){
if(typeof renderOC!=='function')return;
var _r=renderOC;
renderOC=function(){
 var x=_r.apply(this,arguments);
 try{
  var box=el('tb_oc');
  if(box&&typeof DOS!=='undefined'&&DOS&&DOS.oc&&!el('nx_notif_oc')&&typeof nxNotificarResultado==='function'){
   var d=document.createElement('div');d.id='nx_notif_oc';d.className='card';d.style.marginTop='12px';
   d.innerHTML='<h3 style="font-size:14px;margin:0 0 4px">Resultado para os fornecedores</h3>'
    +'<p class="sub">Avisa por e-mail quem venceu e quem n\\u00e3o foi selecionado. Cada fornecedor recebe o aviso uma vez s\\u00f3.</p>'
    +'<div class="acao-bar" style="margin-top:8px"><button class="btn sec" type="button" onclick="nxNotificarResultado(this)">Notificar vencedores e perdedores</button></div>'
    +'<div id="nx_notif_res"></div>';
   box.appendChild(d);
  }
 }catch(e){}
 return x;
};
})();
</script>"""
i = src.rfind("</body>")
assert i > 0
src = src[:i] + JS + "\n" + src[i:]
assert "print" not in JS.lower() and "{{" not in JS
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo4"), exist_ok=True)
open(os.path.join(AQUI, "novo4", "PARSE_Page_Html.txt"), "w", encoding="utf-8").write(src)
print("PARSE_Page_Html novo4:", len(src))
