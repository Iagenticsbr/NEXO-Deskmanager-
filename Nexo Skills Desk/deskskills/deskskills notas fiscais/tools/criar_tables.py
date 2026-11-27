# -*- coding: utf-8 -*-
"""Cria/sincroniza as Tables 'NexoSpend NF - ...' definidas em tables/definicoes.json (idempotente pelo titulo).
A plataforma recusa criar Table ja com muitas colunas ("limite contratado"), mas aceita criar com 1 coluna e
depois editar: por isso cria com a 1a coluna e em seguida edita para a lista completa.
So mexe em Tables cujo titulo comeca com 'NexoSpend NF - '. Grava o mapa em estado.json.
Uso: python tools/criar_tables.py [--apply]"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ, ESTADO, carregar, salvar
APPLY = "--apply" in sys.argv
defs = json.load(open(os.path.join(RAIZ, "tables", "definicoes.json"), encoding="utf-8"))["tables"]
A = Amb(); A.login()
st = carregar(ESTADO); st.setdefault("tables", {})
PERMS = [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}]


def col(name, label, desc):
    return {"name": name, "type": "text", "label": label, "description": desc[:200], "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"}


def put(cab, cols):
    return A.raw("PUT", "/TablesCMaestro", {"Dados": json.dumps({"TTableCMaestro": cab, "TPerms": PERMS, "TColunas": cols}, ensure_ascii=False),
                                             "Menu": "TablesCMaestro", "App": "Panel"})


existentes = {t.get("Titulo"): str(t["Chave"]) for t in A.lista("/TablesCMaestro", "Titulo")}
for d in defs:
    assert d["titulo"].startswith("NexoSpend NF - ")
    ch = existentes.get(d["titulo"])
    print("%-45s %s" % (d["titulo"], ("existe " + ch) if ch else "nova"))
    if not APPLY:
        continue
    cab = {"Chave": "", "Titulo": d["titulo"], "App": "Panel", "Anexo": d["anexo"], "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""}
    if not ch:
        c0 = d["colunas"][0]
        c, resp = put(cab, [col("", c0[0], c0[1])])
        ch = resp.strip().strip('"')
        assert ch.isdigit(), "criacao falhou: %s" % resp[:120]
    ch = "%06d" % int(ch)
    lida = A.um("/TablesCMaestro", ch)
    atuais = lida.get("TColunas") or []
    if [c.get("label") for c in atuais] != [c[0] for c in d["colunas"]]:
        cols = []
        for i, (lab, desc) in enumerate(d["colunas"]):
            cols.append(col(atuais[i]["name"] if i < len(atuais) else "", lab, desc))
        cab["Chave"] = ch
        c, resp = put(cab, cols)
        print("   edicao:", c, resp[:60])
        lida = A.um("/TablesCMaestro", ch)
        atuais = lida.get("TColunas") or []
    labels = [c.get("label") for c in atuais]
    assert labels == [c[0] for c in d["colunas"]], "colunas divergentes em %s: %s" % (d["titulo"], labels)
    assert (lida.get("TTableCMaestro") or {}).get("Anexo") == d["anexo"], "Anexo divergente"
    st["tables"][d["id"]] = {"tid": int(ch), "titulo": d["titulo"], "cols": {c.get("label"): c.get("name") for c in atuais}}
    A.rows(int(ch))  # confere acesso de dados pela API
    salvar(ESTADO, st)
    print("   -> Table %s ok (%d colunas, %s..%s)" % (ch, len(atuais), atuais[0]["name"], atuais[-1]["name"]))
if not APPLY:
    print("dry-run: use --apply")
