# -*- coding: utf-8 -*-
"""Re-deploy apenas do PARSE_Page_Html (ajuste visual: coluna de valor nas barras). Uso: [--apply]"""
import sys, importlib
import dash_front
importlib.reload(dash_front)
from dm_deploy import patch_block

html = dash_front.build_html()
assert "Sala de Comando" in html and "flex:0 0 94px" in html

def fn(_old):
    return html

bk = patch_block("8704", "PARSE_Page_Html", fn, "DASH-HTMLFIX", apply="--apply" in sys.argv)
print("done", bk)
