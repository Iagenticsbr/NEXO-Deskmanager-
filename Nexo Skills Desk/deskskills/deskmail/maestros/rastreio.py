# =====================================================================
# DeskMail - Rastreio (endpoint PUBLICO, sem ticket)
# Abertura (pixel), clique (redirect) e descadastro (pagina). Grava o
# evento e devolve HTML. Usa #python,resultado! e NUNCA ecoa o token.
# =====================================================================
def _buscar_envio(uid):
    regs = ler("envios", {"uid": uid})
    return regs[0] if regs else None


def _suprimir(email, motivo, campanha_k=""):
    e = str(email or "").strip().lower()
    if not e:
        return
    ja = ler("supressao", {"email": e})
    if ja:
        return
    gravar("supressao", {"email": e, "motivo": motivo, "data_hora": agora_txt(), "campanha_k": campanha_k, "detalhe": motivo})


def _pixel():
    return '<html><head><meta charset="UTF-8"></head><body></body></html>'


def _redirect(url):
    if not (str(url)[:4].lower() == "http"):
        url = "https://"
    meta = url.replace('"', "%22").replace("<", "%3C").replace(">", "%3E")
    return ('<html lang="pt-BR"><head><meta charset="UTF-8"><meta http-equiv="refresh" content="0;url=' + meta + '">'
            '<title>Redirecionando</title></head><body style="font:14px Arial,sans-serif;color:#555;padding:24px">'
            'Redirecionando... <a href="' + meta + '">Clique aqui</a>.'
            '<script>location.replace(' + json.dumps(url) + ')</script></body></html>')


def _pagina_descadastro(ok, email):
    msg = ("Pronto! O e-mail <b>" + email + "</b> foi removido da lista e nao recebera mais mensagens desta conta."
           if ok else "Nao foi possivel identificar o seu cadastro, mas a sua preferencia foi registrada.")
    return ('<html lang="pt-BR"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Descadastro</title></head><body style="margin:0;background:#f3f5fb;font:15px/1.5 Arial,sans-serif;color:#2a2f3a">'
            '<div style="max-width:460px;margin:60px auto;background:#fff;border-radius:14px;padding:32px;box-shadow:0 8px 30px rgba(20,30,60,.08)">'
            '<h2 style="margin:0 0 12px;color:#0237FF">Descadastro confirmado</h2><p>' + msg + '</p>'
            '<p style="color:#8a93a6;font-size:13px;margin-top:20px">DeskMail</p></div></body></html>')


def _inc(v):
    try:
        return str(int(str(v or "0") or "0") + 1)
    except Exception:
        return "1"


def principal():
    s = str(B.get("s") or "")

    def valido(uid):
        return uid and hmac.compare_digest(s, sig_uid(uid))

    if B.get("e"):
        uid = re.sub(r"[^0-9a-f]", "", str(B.get("e")))
        if valido(uid):
            ev = _buscar_envio(uid)
            if ev:
                campos = {"aberturas": _inc(ev.get("aberturas")), "atualizado_em": agora_txt()}
                if not ev.get("aberto_em"):
                    campos["aberto_em"] = agora_txt()
                gravar("envios", campos, ev["_k"])
        return {"resto": _pixel()}

    if B.get("c"):
        uid = re.sub(r"[^0-9a-f]", "", str(B.get("c")))
        try:
            l = int(str(B.get("l") or "0") or "0")
        except Exception:
            l = 0
        destino = ""
        if valido(uid):
            ev = _buscar_envio(uid)
            if ev:
                campos = {"cliques": _inc(ev.get("cliques")), "atualizado_em": agora_txt()}
                if not ev.get("clicado_em"):
                    campos["clicado_em"] = agora_txt()
                if not ev.get("aberto_em"):
                    campos["aberto_em"] = agora_txt()
                gravar("envios", campos, ev["_k"])
                camps = [c for c in ler("campanhas") if c["_k"] == str(ev.get("campanha_k"))]
                if camps:
                    links = uz(camps[0].get("links_json"), []) or []
                    if 0 <= l < len(links):
                        destino = links[l]
        return {"resto": _redirect(destino)}

    if B.get("u"):
        uid = re.sub(r"[^0-9a-f]", "", str(B.get("u")))
        email = ""
        if valido(uid):
            ev = _buscar_envio(uid)
            if ev:
                email = ev.get("email") or ""
                if not ev.get("descadastro_em"):
                    gravar("envios", {"descadastro_em": agora_txt(), "atualizado_em": agora_txt()}, ev["_k"])
                _suprimir(email, "descadastro", ev.get("campanha_k"))
        return {"resto": _pagina_descadastro(bool(email), email)}

    return {"resto": "<html><body style='font:14px Arial'>DeskMail</body></html>"}
