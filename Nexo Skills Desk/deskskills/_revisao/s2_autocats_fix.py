# -*- coding: utf-8 -*-
"""S2: completa as 5 auto-categorias 'Nexo - Suporte - X' com subcategoria e tipo (copiados de auto-categorias existentes)."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import s2_build as sb
from r28_env import amb
A = amb("iagentics"); H = {"Authorization": A.tok, "Content-Type": "application/json"}
st = sb.estado(); APPLY = "--apply" in sys.argv
MODELO = {"bug": "7898", "duvida": "7899", "configuracao": "7900", "acesso": "7930", "melhoria": "7822"}
def le(ch):
    return (requests.post("https://api.desk.ms/AutoCategorias", headers=H, json={"Chave": str(ch)}, timeout=40).json() or {}).get("TAutoCategoria") or {}
for tipo, ch in st["autocats"].items():
    m = le(MODELO[tipo]); sub = (m.get("CodSubCategoria") or [{}])[0]; tp = (m.get("CodTipo") or [{}])[0]
    if tipo == "melhoria":
        sub = (le("7898").get("CodSubCategoria") or [{}])[0]
    a = le(ch)
    print(tipo, ch, a.get("Assunto"), "| modelo", MODELO[tipo], m.get("Assunto"), "->", sub.get("text"), sub.get("sequence"), "/", tp.get("text"), tp.get("sequence"),
          "| atual:", (a.get("CodSubCategoria") or [{}])[0].get("sequence"), (a.get("CodTipo") or [{}])[0].get("sequence"))
    if not APPLY or (a.get("CodSubCategoria") and a.get("CodTipo")):
        continue
    corpo = {"TAutoCategoria": {"Chave": str(ch), "Assunto": a["Assunto"], "CodGrupo": "000006", "TipoOcorrencia": (a.get("CodTipoOcorrencia") or [{}])[0].get("sequence") or "000009",
                                "Impacto": "000002", "Urgencia": "000002", "CodProblema": sub.get("sequence"), "CodProblemaTipo": tp.get("sequence"), "Portal": "off", "HideOperador": "off"}}
    r = requests.put("https://api.desk.ms/AutoCategorias", headers=H, json=corpo, timeout=60)
    a2 = le(ch)
    print("   gravado:", r.status_code, r.text[:50], "| agora:", (a2.get("CodSubCategoria") or [{}])[0].get("text"), "/", (a2.get("CodTipo") or [{}])[0].get("text"), "| grupo", (a2.get("CodGrupo") or [{}])[0].get("text"), "| portal", a2.get("Portal"))
