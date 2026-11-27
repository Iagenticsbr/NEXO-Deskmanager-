# -*- coding: utf-8 -*-
"""Monta shell_v4.html a partir da casca VIVA (live/8238_shell_live_0810.html):
 - CSS novo (blocos, graficos, popup), HTML do popup, motor de chat novo (JS), ancoras de integracao.
Cada substituicao exige ancora unica. Resultado deve ser cp1252-safe (a plataforma grava em cp1252)."""
import re, sys

SRC = "live/8238_shell_live_0810.html"


def build():
    h = open(SRC, encoding="utf-8").read()
    css = open("r9_shell.css", encoding="utf-8").read()
    pop = open("r9_shell_pop.html", encoding="utf-8").read()
    eng = open("r9_shell_engine.js", encoding="utf-8").read()

    def once(a):
        assert h.count(a) == 1, "ancora nao unica (%d): %r" % (h.count(a), a[:70])

    # corrige o '→' que a plataforma gravou como '?' na casca viva
    a = "esc(h.delegacao.inicio)+' ? '+esc(h.delegacao.fim)"
    once(a)
    h = h.replace(a, "esc(h.delegacao.inicio)+' a '+esc(h.delegacao.fim)", 1)
    # 1) CSS
    a = "</style>\n</head>"
    once(a)
    h = h.replace(a, css + a, 1)
    # 2) HTML do popup (antes do primeiro <script>)
    a = "</div>\n<script>\nvar IC="
    once(a)
    h = h.replace(a, "</div>\n" + pop + "<script>\nvar IC=", 1)
    # 3) injecao no formulario: o proprio formulario fala com a casca; so avisa que carregou
    i0 = h.index("if(id==='rc'){s+=';window.addEventListener(\"message\"")
    i1 = h.index("if(key==='cfg'&&v){")
    h = h[:i0] + "if(id==='rc'){s+=';window.addEventListener(\"load\",function(){try{parent.postMessage({nx:\"rc-ready\"},\"*\")}catch(e){}})'}\n" + h[i1:]
    # 4) ir(): atualiza o popup a cada navegacao
    a = "renderNav();closeMenu()}\nvar RC_READY"
    once(a)
    h = h.replace(a, "renderNav();closeMenu();popTela()}\nvar RC_READY", 1)
    # 5) remove ponte antiga (RC_READY .. abrirRC) -> sera redefinida no motor
    i0 = h.index("var RC_READY=false,MIA_PEND=null;")
    i1 = h.index("function esc(s)")
    h = h[:i0] + h[i1:]
    # 6) remove home()/chips()/falhaMia antigos: de 'var HIST=[],BUSY=false;' ate 'function falhaMia'
    i0 = h.index("var HIST=[],BUSY=false;")
    i1 = h.index("function falhaMia()")
    h = h[:i0] + h[i1:]
    # 7) troca o bloco de comandos/chat antigo pelo motor novo
    i0 = h.index("/* ---- menu de comandos de barra ---- */")
    i1 = h.index("document.getElementById('bm').addEventListener('click',toggleMenu);")
    h = h[:i0] + eng + h[i1:]
    # 8) inicializacao
    a = "home();renderNav();\n</script>"
    once(a)
    h = h.replace(a, "popInit();home();renderNav();\n</script>", 1)
    # 9) o texto da descricao do item 'Abrir RC'
    h = h.replace("Abra uma requisição de compra, com ajuda da MIA.", "Abra uma requisição de compra com visualização ao vivo e ajuda da MIA.")
    assert "{{" in h and h.count("{{") == 2, h.count("{{")
    h.encode("cp1252")
    return h


if __name__ == "__main__":
    h = build()
    open("shell_v4.html", "w", encoding="utf-8").write(h)
    print("shell_v4.html", len(h))
