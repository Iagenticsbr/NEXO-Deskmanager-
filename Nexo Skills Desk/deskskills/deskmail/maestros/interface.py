# =====================================================================
# DeskMail - Interface do App
# Painel faz POST com operador_cod -> {type, base64} com a pagina e um
# ticket assinado (12 h). GET direto: pagina sem ticket (sem acesso).
# =====================================================================
PAGINA_Z = "__PAGINA_Z__"
MODO_SPACE = "__MODO_SPACE__"


def admin_desk(op):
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
    html = zlib.decompress(base64.urlsafe_b64decode(PAGINA_Z.encode("ascii"))).decode("utf-8")
    html = html.replace("__TICKET__", tk)
    if MODO_SPACE == "S":
        # aba do Space: o bloco seguinte devolve HTML puro (o Space nao entende o envelope {type, base64})
        return {"b64": base64.b64encode(html.encode("utf-8")).decode("ascii")}
    return {"type": "text/html", "base64": base64.b64encode(html.encode("utf-8")).decode("ascii")}
