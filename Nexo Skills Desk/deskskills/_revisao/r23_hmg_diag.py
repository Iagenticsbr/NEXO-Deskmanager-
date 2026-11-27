# -*- coding: utf-8 -*-
"""R23 (SO LEITURA no hmg): inventario do iagenticshmg + abre o NEXO do hmg como o Space abre (POST com contexto do operador)."""
import sys, json, re, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import requests
from r23_env import Amb
A = Amb("hmg"); A.login(); print("login hmg ok; prefixo", A.prefixo)
ms = A.lista("/Maestro"); print("Maestros:", len(ms)); [print("  ", m["Chave"], m.get("Nome")) for m in sorted(ms, key=lambda x: int(x["Chave"]))]
em = A.lista("/EmbedMaestro", "Titulo"); print("Embeds:", len(em))
for e in em:
    d = A.um("/EmbedMaestro", e["Chave"]).get("TEmbedMaestro") or {}
    print("  ", e["Chave"], d.get("Titulo"), "| CodMaestro", d.get("CodMaestro"), "| aba", d.get("NomeAbaOper"), "| menu", d.get("NomeMenuOper"), "| portal", d.get("NomeMenuPortal"), "| PermPerf", repr(d.get("PermPerf")))
cr = A.lista("/CronMaestro"); print("Crons:", len(cr))
for c in cr:
    d = A.um("/CronMaestro", c["Chave"]); t = d.get("TCronMaestro") or {}
    print("  ", c["Chave"], t.get("Nome"), "Tipo", t.get("Tipo"), "| ativo", (d.get("TCron") or {}).get("Ativar"))
tb = A.lista("/TablesCMaestro", "Titulo"); print("Tables:", len(tb))
nexo = [m for m in ms if m.get("Nome") == "NEXO"]
if nexo:
    k = nexo[0]["Chave"]; d, f = A.pull(k); tm = d["TMaestro"]
    print("\nNEXO no hmg:", k, "| cron do fluxo:", f.get("cron"))
    consts = dict((c["key"], c["value"]) for c in f.get("constants") or [])
    for kk in ("CST_PREFIXO_AMBIENTE", "CST_SOLICITACAO_PORTAL", "CST_IMPACTO_PADRAO", "CST_URGENCIA_BAIXA", "CST_URGENCIA_MEDIA", "CST_URGENCIA_ALTA", "CST_URGENCIA_CRITICA", "CST_AUTOCAT_CAD_FORNECEDOR", "CST_NX_MASTERS", "CST_API_BASE", "CST_TABLE_RC_URL"):
        print("   ", kk, "=", str(consts.get(kk))[:90])
    print("    CST_MAESTRO_URL/VALIDADOR_URL hosts:", re.findall(r"token=([a-z0-9\-]+)\.(\d+)", consts.get("CST_MAESTRO_URL", "") + " " + consts.get("CST_VALIDADOR_URL", "")))
    fr = json.loads(base64.b64decode(consts.get("CST_NX_FRAMES_B64") or "e30=").decode())
    print("    frames:", {a: (re.findall(r"token=([a-z0-9\-]+)\.(\d+)", str(b)) or str(b)[:40]) for a, b in fr.items()})
    for op in ("1", "4"):
        r = requests.post(tm["Token"], json={"prefixo": A.prefixo, "operador_cod": op, "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=120)
        t = r.text
        print("\n  POST como Space operador %s: HTTP %d, %d bytes, ct %s, inicio: %s" % (op, r.status_code, len(t), r.headers.get("Content-Type"), t[:160].replace("\n", " ")))
        try:
            j = r.json()
            if isinstance(j, dict):
                print("   chaves:", list(j.keys())[:15])
                if j.get("nx_b64"):
                    nx = json.loads(base64.b64decode(j["nx_b64"]).decode())
                    print("   nx:", {k2: (v if k2 != "ctx" else ("<%d>" % len(v))) for k2, v in nx.items() if k2 != "frames"}, "| frames:", list((nx.get("frames") or {}).keys()))
        except Exception as e:
            print("   nao-JSON:", e)
