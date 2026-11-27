# =====================================================================
# NexoSpend NF - Interface do App
# Aberto pelo Painel (POST com operador_cod): devolve {type, base64} com a
# pagina e um ticket assinado (12 h). GET direto: pagina sem ticket.
# =====================================================================
PAGINA_Z = "__PAGINA_Z__"
MODO_SPACE = "__MODO_SPACE__"


def nome_operador(op):
    try:
        r = requests.post(API + "/Operadores/lista", headers=H(), timeout=20,
                          json={"Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on"}, "Pesquisa": "", "Ativo": "S", "Filtro": {}})
        for x in (r.json() or {}).get("root") or []:
            if str(x.get("Chave")) == str(op):
                return ("%s %s" % (x.get("Nome") or "", x.get("Sobrenome") or "")).strip()
    except Exception:
        pass
    return ""


def admin_desk(op):
    """A aba do Space nem sempre manda perfil_cod: confirma no cadastro do operador se ele e administrador do Desk."""
    try:
        r = requests.post(API + "/Operadores", headers=H(), timeout=20, json={"Chave": str(op)})
        o = (r.json() or {}).get("TOperador") or {}
        return str(o.get("Admin") or "").upper() == "S"
    except Exception:
        return False


def principal():
    op = re.sub(r"\D", "", str(B.get("operador_cod") or ""))
    perfil = re.sub(r"\D", "", str(B.get("perfil_cod") or ""))
    if op and not perfil and admin_desk(op):
        perfil = "4"
    tk = ""
    if op:
        m = "%s|%s|%d" % (op, perfil, int(time.time()) + 43200)
        tk = m + "|" + assinar(m)
        try:
            ex = [u for u in usuarios() if u.get("operador_cod") == op]
            if perfil == "4" and not ex:
                # primeiro acesso de um administrador do Desk: cadastra como admin (+ gestor se nao houver nenhum)
                tem_gestor = any("gestor" in (uz(u.get("perfis"), []) or []) for u in usuarios())
                gravar("usuarios", {"operador_cod": op, "nome": nome_operador(op) or ("Operador " + op), "perfis": ["admin"] + ([] if tem_gestor else ["gestor", "analista"]),
                                    "categorias": [], "ativo": "S", "criado_em": agora_txt()})
        except Exception:
            pass
    html = zlib.decompress(base64.urlsafe_b64decode(PAGINA_Z.encode("ascii"))).decode("utf-8")
    html = html.replace("__TICKET__", tk)
    if MODO_SPACE == "S":
        # aba do Space: o bloco seguinte devolve HTML puro (o Space nao entende o envelope {type, base64})
        return {"b64": base64.b64encode(html.encode("utf-8")).decode("ascii")}
    return {"type": "text/html", "base64": base64.b64encode(html.encode("utf-8")).decode("ascii")}
