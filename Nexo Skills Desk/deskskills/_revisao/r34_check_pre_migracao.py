# -*- coding: utf-8 -*-
"""R34 (SO LEITURA): checagem antes da 1a migracao real + procura de campo de pasta nos Maestros.
Uso: python r34_check_pre_migracao.py [iagentics|hmg]. Nao grava nada no Desk; nao imprime segredos."""
import sys, os, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb

nome = sys.argv[1] if len(sys.argv) > 1 else "iagentics"
A = amb(nome)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r34_out_%s.json" % nome)
res = {"ambiente": A.prefixo}

def todos(caminho):
    vistos = {}
    for ativo in ("1", ""):
        for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
                  [{"Coluna": "Nome", "Direcao": "true"}], [{"Coluna": "Nome", "Direcao": "false"}]):
            r = A.post(caminho + "/lista", {"Pesquisa": "", "Ativo": ativo, "Ordem": o}, App="Panel", Mobile="false")
            for x in r.get("root") or []:
                x.setdefault("_ativo", set()).add(ativo or "todos")
                k = str(x.get("Chave"))
                if k in vistos:
                    vistos[k]["_ativo"] |= x["_ativo"]
                else:
                    vistos[k] = x
    L = sorted(vistos.values(), key=lambda x: int(x["Chave"]) if str(x["Chave"]).isdigit() else 0)
    for x in L:
        x["_ativo"] = sorted(x["_ativo"])
    return L

M = todos("/Maestro")
res["maestro_campos_lista"] = sorted({k for x in M for k in x.keys()})
res["maestros"] = M
res["tables"] = [{"Chave": t.get("Chave"), "Titulo": t.get("Titulo")} for t in todos("/TablesCMaestro")]
res["embeds"] = [{"Chave": e.get("Chave"), "Nome": e.get("Nome") or e.get("Titulo")} for e in todos("/EmbedMaestro")]
res["crons"] = [{"Chave": c.get("Chave"), "Nome": c.get("Nome") or c.get("Titulo")} for c in todos("/CronMaestro")]

# detalhe de 1 Maestro (campos do TMaestro) para achar pasta/grupo
if M:
    d = A.post("/Maestro", {"Chave": str(M[0]["Chave"])}, Origem="Construtor", App="Ticket")
    tm = d.get("TMaestro") or {}
    res["maestro_campos_detalhe"] = sorted(tm.keys())
    res["maestro_campos_detalhe_topo"] = sorted(d.keys())
    res["maestro_detalhe_valores_curtos"] = {k: v for k, v in tm.items() if k != "Fluxo" and len(str(v)) < 120}

# 8923 publicado x codigo local
if nome == "iagentics":
    d, fl = A.pull(8923)
    txt = json.dumps(fl, ensure_ascii=False)
    local = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_migrador_backend.py"), encoding="utf-8").read()
    marcas = ["SELF_NOMES = ", "NAO_MIGRAR_MAESTROS = ", "NAO_MIGRAR_TABLE = ", "criar_seguro", "incerto"]
    res["8923_marcas_publicado"] = {m: (m in txt) for m in marcas}
    i = txt.find("NAO_MIGRAR_MAESTROS = ")
    res["8923_nao_migrar_publicado"] = txt[i:i + 160] if i >= 0 else None
    res["8923_tamanho_fluxo"] = len(txt)

json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("ok ->", OUT)
print("campos lista:", res["maestro_campos_lista"])
print("campos detalhe:", res.get("maestro_campos_detalhe"))
print("maestros:", len(M), "tables:", len(res["tables"]), "embeds:", len(res["embeds"]), "crons:", len(res["crons"]))
