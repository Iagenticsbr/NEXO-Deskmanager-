# -*- coding: utf-8 -*-
"""cvhhmg: inclui o perfil 18 (TI - Geral - Administrador, perfil do operador da chave de API) nas permissoes das
Tables do Nexo, mantendo as permissoes atuais e as colunas como estao. Backup por table antes.
Uso: python fix_perms.py 000010 [000011 ...] | --todas"""
import sys, os, json, time, re, urllib.parse
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__)); BK = os.path.join(AQUI, "backup-tables"); os.makedirs(BK, exist_ok=True)
NOVO = "18"
A = Amb("cvhhmg"); A.login()
LOG = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))
TODAS = [str(v).zfill(6) for v in LOG["mapa"]["tables"].values()]
alvos = TODAS if "--todas" in sys.argv else [a for a in sys.argv[1:] if a.isdigit()]

def pid(cod):
    try: return str(list(json.loads(cod)[0].keys())[0])
    except Exception: return str(cod)

def assin(cols):
    return [(c.get("name"), c.get("type"), c.get("label")) for c in cols]

res = []
for ch in alvos:
    t = A.um("/TablesCMaestro", ch)
    T = t.get("TTableCMaestro") or {}; cols = t.get("TColunas") or []; perms = t.get("TPerms") or []
    json.dump(t, open(os.path.join(BK, "table-%s-%s.json" % (ch, time.strftime("%Y%m%dT%H%M%S"))), "w", encoding="utf-8"), ensure_ascii=False)
    atuais = [pid(p.get("CodPerfil")) for p in perms]
    if NOVO in atuais:
        res.append((ch, T.get("Titulo"), "ja tinha", atuais)); continue
    novas_perms = []
    for p in perms:
        q = dict(p); q["CodPerfil"] = pid(p.get("CodPerfil")); q["Ex"] = "0"; novas_perms.append(q)
    novas_perms.append({"CodPerfil": NOVO, "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"})
    cab = {"Chave": ch, "Titulo": T.get("Titulo"), "App": T.get("App") or "Panel", "Anexo": T.get("Anexo") or "N",
           "AISearch": str(T.get("AISearch") or "0"), "AIRetorno": str(T.get("AIRetorno") or "0"), "DispBIs": str(T.get("DispBIs") or "0"),
           "Kanban": T.get("Kanban") or "", "CamposExtras": T.get("CamposExtras") or ""}
    ncols = []
    for c in cols:
        c2 = dict(c); c2["Ex"] = "0"; ncols.append(c2)
    corpo = "Dados=" + urllib.parse.quote(json.dumps({"TTableCMaestro": cab, "TPerms": novas_perms, "TColunas": ncols}, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
    code, txt = A.raw("PUT", "/TablesCMaestro", corpo)
    time.sleep(1)
    t2 = A.um("/TablesCMaestro", ch)
    depois = [pid(p.get("CodPerfil")) for p in (t2.get("TPerms") or [])]
    cols_iguais = assin(t2.get("TColunas") or []) == assin(cols)
    T2 = t2.get("TTableCMaestro") or {}
    cab_igual = all(str(T2.get(k)) == str(T.get(k)) for k in ("Titulo", "Anexo", "App"))
    res.append((ch, T.get("Titulo"), "PUT %s %s" % (code, txt[:40]), atuais, "->", depois, "colunas_iguais=%s cab_igual=%s" % (cols_iguais, cab_igual)))
    if not (cols_iguais and cab_igual and NOVO in depois):
        print("PAROU: verificacao falhou em", ch); break
for r in res: print(r)
