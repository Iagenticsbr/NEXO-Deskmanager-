#!/usr/bin/env python3
"""Gera src/shared/icons.svg.html a partir do Phosphor Icons (MIT), peso "bold".
Uso: python tools/fetch_icons.py   (precisa de internet só nessa hora; o resultado é versionado)"""
import re, urllib.request, os
BASE = "https://cdn.jsdelivr.net/npm/@phosphor-icons/core@2.1.1/assets/bold/%s-bold.svg"
MAP = {  # id do Nexo -> nome Phosphor
 "menu":"list","x":"x","check":"check","check-circle":"check-circle","alert":"warning","info":"info","search":"magnifying-glass",
 "plus":"plus","minus":"minus","trash":"trash","edit":"pencil-simple","paperclip":"paperclip","upload":"upload-simple",
 "download":"download-simple","send":"paper-plane-tilt","mail":"envelope-simple","clock":"clock","calendar":"calendar-blank",
 "file":"file-text","users":"users","user":"user","building":"buildings","package":"package","truck":"truck","key":"key",
 "refresh":"arrows-clockwise","settings":"gear","sparkles":"sparkle","bot":"robot","chevron-right":"caret-right",
 "chevron-down":"caret-down","chevron-up":"caret-up","arrow-left":"arrow-left","arrow-right":"arrow-right",
 "external":"arrow-square-out","chart":"chart-bar","pie":"chart-pie-slice","trend":"trend-up","shield":"shield-check",
 "dollar":"currency-dollar","eye":"eye","bell":"bell","home":"house","layers":"stack","filter":"funnel","star":"star",
 "message":"chat-circle","history":"clock-counter-clockwise","copy":"copy","lock":"lock","cart":"shopping-cart",
 "laptop":"laptop","gift":"gift","hammer":"hammer","cap":"graduation-cap","ticket":"ticket","bed":"bed","wrench":"wrench",
 "megaphone":"megaphone","repeat":"repeat","columns":"columns","list":"list-bullets","award":"seal-check","moon":"moon",
 "sun":"sun","sidebar":"sidebar-simple","kanban":"kanban","table":"table","receipt":"receipt","clipboard":"clipboard-text",
 "warning-circle":"warning-circle","funnel":"funnel","dots":"dots-three","handshake":"handshake","scales":"scales",
 "tray":"tray","target":"target","flag":"flag","pulse":"pulse","link":"link","lightning":"lightning",
}
out = ['<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true"><defs>']
for i, n in MAP.items():
    try:
        s = urllib.request.urlopen(BASE % n, timeout=20).read().decode()
    except Exception as e:
        print("FALHOU", i, n, e); continue
    inner = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", s.strip()); inner = re.sub(r'<rect[^>]*fill="none"[^>]*/>', "", inner)
    out.append('<symbol id="i-%s" viewBox="0 0 256 256">%s</symbol>' % (i, inner))
# marca IAgentics (símbolo oficial recriado em vetor; ver src/brand/mark.svg) + gradiente da marca
out.append('<linearGradient id="nx-grad" gradientUnits="userSpaceOnUse" x1="14" y1="0" x2="316" y2="0"><stop offset="0" stop-color="#6B9EF8"/><stop offset=".38" stop-color="#6C66F3"/><stop offset=".72" stop-color="#7607E8"/><stop offset="1" stop-color="#3B1478"/></linearGradient>')
out.append('<symbol id="nx-mark" viewBox="0 0 330 243"><g fill="none" stroke="url(#nx-grad)" stroke-width="14"><circle cx="45" cy="121" r="24"/><circle cx="45" cy="201" r="24"/><circle cx="125" cy="41" r="24"/><circle cx="125" cy="121" r="24"/><circle cx="125" cy="201" r="24"/><circle cx="205" cy="121" r="24"/><circle cx="285" cy="201" r="24"/><path d="M45 145v32M125 65v32M142 184l46-46M222 138l46 46"/></g></symbol>')
out.append("</defs></svg>\n")
p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "shared", "icons.svg.html")
open(p, "w", encoding="utf-8").write("\n".join(out)); print("ok", len(MAP), "ícones ->", p, os.path.getsize(p), "bytes")
