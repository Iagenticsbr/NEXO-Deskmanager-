# -*- coding: utf-8 -*-
"""SO LEITURA (iagentics): extrai de cada Maestro do Nexo blocos, acoes, tables, chamadas a outros Maestros,
constantes, crons; de cada Table Nexo_* as colunas; embeds e crons. Salva inventario.json (sem segredos)."""
import sys, json, re, os, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
OUT = os.path.dirname(os.path.abspath(__file__))
A = Amb("iagentics"); A.login()
MAESTROS = [8238, 8286, 8276, 8162, 8195, 8197, 8451, 8474, 8495, 8557, 8653, 8657, 8684, 8704, 8784]
SEG = re.compile(r"(?i)secret|senha|password|token|key|auth")
inv = {"maestros": {}, "tables": {}, "embeds": [], "crons": []}
for ch in MAESTROS:
    d, f = A.pull(ch)
    tm = d["TMaestro"]
    s = json.dumps(f, ensure_ascii=False).replace('\\"', '"').replace("\\n", "\n").replace("\\'", "'")
    blocos = [(b.get("name"), "python" if "#python" in str(b.get("jsonata", ""))[:20] else ("jsonata" if b.get("jsonata") else ("http" if b.get("url") or b.get("method") else ""))) for b in f.get("config", [])]
    acoes = collections.Counter()
    for rx in (r'acao\s*==\s*["\']([^"\']{2,40})["\']', r'_acao\s*==\s*["\']([^"\']{2,40})["\']', r'case\s*==\s*["\']([^"\']{2,40})["\']',
               r'"acao"\s*:\s*"([A-Za-z_ ]{3,40})"', r'acao\s+in\s*\(([^)]{3,400})\)', r'["\']([A-Z][A-Za-z]{3,40})["\']\s*:\s*a_\w+'):
        for m in re.finditer(rx, s):
            g = m.group(1)
            if "," in g or "'" in g or '"' in g:
                for x in re.findall(r'["\']([^"\']{2,40})["\']', g): acoes[x] += 1
            else: acoes[g] += 1
    tabs = collections.Counter()
    for m in re.finditer(r"TablesMaestro(\d+)\b", s): tabs[int(m.group(1))] += 1
    for m in re.finditer(r"\(\s*H\s*,\s*(\d+)", s): tabs[int(m.group(1))] += 1
    for m in re.finditer(r"(?:_TID|_tid|tid)\s*=\s*(\d+)", s): tabs[int(m.group(1))] += 1
    escrita = collections.Counter()
    for m in re.finditer(r"(?:_put|put_row|_salvar|table_save|_ins|_upd)\w*\(\s*H?\s*,?\s*(\d+)", s): escrita[int(m.group(1))] += 1
    for m in re.finditer(r'requests\.put\([^)]*TablesMaestro(\d+)', s): escrita[int(m.group(1))] += 1
    chamadas = collections.Counter(int(x) for x in re.findall(r"token=iagentics\.(\d+)\.", s) if int(x) != ch)
    apis = sorted(set(re.findall(r"api\.desk\.ms/([A-Za-z]+(?:/[A-Za-z]+)?)", s)) | set(re.findall(r'["\'](/(?:Usuarios|Clientes|Operadores|Chamados\w*|Departamentos|Locais|CentroCusto\w*|AutoCategorias|Login/autenticar)[\w/]*)["\']', s)))
    csts = [c["key"] for c in f.get("constants", [])]
    inv["maestros"][ch] = {"nome": tm.get("Nome"), "versao": tm.get("Versao"), "blocos": blocos, "acoes": dict(acoes),
                           "tables": dict(tabs), "escrita": dict(escrita), "chama": dict(chamadas), "apis": apis,
                           "constantes": csts, "crons": f.get("cron") or [], "ia": len(re.findall(r"deskmanager\.ai\.prompt|ai\.prompt", s)),
                           "smtp": len(re.findall(r"(?i)smtp", s)), "tamanho": len(s), "arvore": f.get("tree", "")[:4000]}
    print(ch, tm.get("Nome"), "| acoes", len(acoes), "| tables", sorted(tabs), "| chama", sorted(chamadas))
for t in A.lista("/TablesCMaestro", "Titulo"):
    tt = A.um("/TablesCMaestro", t.get("Chave"))
    T = tt.get("TTableCMaestro") or {}
    if not str(T.get("Titulo", "")).startswith("Nexo_") or str(T.get("Titulo")).startswith("Nexo_Manager"): continue
    inv["tables"][int(t["Chave"])] = {"titulo": T.get("Titulo"), "anexo": T.get("Anexo"),
        "colunas": [(c.get("name"), c.get("label"), c.get("type"), c.get("description")) for c in tt.get("TColunas") or []],
        "perms": [p.get("CodPerfil") for p in tt.get("TPerms") or []]}
for e in A.lista("/EmbedMaestro", "Titulo"):
    dd = A.um("/EmbedMaestro", e.get("Chave")).get("TEmbedMaestro") or {}
    inv["embeds"].append({k: dd.get(k) for k in ("Chave", "Titulo", "CodMaestro", "NomeAbaOper", "NomeMenuOper", "NomeMenuPortal", "App")})
cr = A.post("/CronMaestro/lista", {"Pesquisa": "", "Ativo": "", "Ordem": []}, App="Panel", Mobile="false")
for c in cr.get("root") or []:
    dd = A.um("/CronMaestro", c.get("Chave"))
    inv["crons"].append({"Chave": c.get("Chave"), "Nome": c.get("Nome"), "raw_keys": list((dd.get("TCronMaestro") or dd).keys())[:30],
                         "agenda": {k: v for k, v in (dd.get("TCronMaestro") or {}).items() if not SEG.search(k) and k in ("Ativo", "Horario", "Hora", "Intervalo", "Frequencia", "Dias", "Periodo", "Url", "Metodo")}})
json.dump(inv, open(os.path.join(OUT, "inventario.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("tables:", sorted(inv["tables"]), "| embeds:", len(inv["embeds"]), "| crons:", [c["Nome"] for c in inv["crons"]])
