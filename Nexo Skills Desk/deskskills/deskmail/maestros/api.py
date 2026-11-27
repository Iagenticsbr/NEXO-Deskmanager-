# =====================================================================
# DeskMail - API do App (acoes autenticadas por ticket + cron interno)
# Config SMTP/IMAP, templates, campanhas, envio em massa, monitor e
# varredura IMAP (respostas/bounces). IMAP e feito sobre socket+ssl
# porque imaplib e bloqueado no sandbox.
# =====================================================================
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import make_msgid, formataddr, parseaddr

URL_RASTREIO = "__URL_RASTREIO__"
LOTE = 40


# ------------------------------------------------------------ SMTP
def smtp_conf():
    c = cfg("smtp", {}) or {}
    return {"host": c.get("host", ""), "porta": int(str(c.get("porta") or "587") or "587"),
            "seguranca": c.get("seguranca", "starttls"), "usuario": c.get("usuario", ""),
            "senha": decifrar(c.get("senha_cif", "")), "remetente": c.get("remetente", ""),
            "nome_remetente": c.get("nome_remetente", ""), "responder_para": c.get("responder_para", "")}


def smtp_abrir(s):
    if not (s["host"] and s["usuario"] and s["senha"]):
        raise Falha("Configure o servidor SMTP em Configuracoes antes de enviar.")
    if s["porta"] == 465 or s["seguranca"] == "ssl":
        srv = smtplib.SMTP_SSL(s["host"], s["porta"], timeout=30)
    else:
        srv = smtplib.SMTP(s["host"], s["porta"], timeout=30)
        srv.ehlo()
        if s["seguranca"] != "nenhuma":
            srv.starttls()
            srv.ehlo()
    srv.login(s["usuario"], s["senha"])
    return srv


def remetente_fmt(s):
    end = s["remetente"] or s["usuario"]
    return formataddr((s["nome_remetente"] or "", end)), end


# ------------------------------------------------------------ IMAP minimo (socket+ssl)
class Imap:
    def __init__(self, host, porta=993, timeout=25):
        raw = socket.create_connection((host, porta), timeout=timeout)
        ctx = ssl.create_default_context()
        self.s = ctx.wrap_socket(raw, server_hostname=host)
        self.s.settimeout(timeout)
        self.buf = b""
        self.n = 0
        self._readline()

    def _readline(self):
        while b"\r\n" not in self.buf:
            d = self.s.recv(8192)
            if not d:
                break
            self.buf += d
        linha, _, self.buf = self.buf.partition(b"\r\n")
        return linha

    def _ler(self, n):
        while len(self.buf) < n:
            d = self.s.recv(8192)
            if not d:
                break
            self.buf += d
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def cmd(self, nome, args=""):
        self.n += 1
        tag = ("d%03d" % self.n).encode()
        linha = tag + b" " + nome.encode() + ((b" " + args.encode("utf-8")) if args else b"") + b"\r\n"
        self.s.sendall(linha)
        linhas = []
        while True:
            l = self._readline()
            m = re.search(rb"\{(\d+)\}$", l)
            if m:
                corpo = self._ler(int(m.group(1)))
                linhas.append(l + b"\r\n" + corpo)
                continue
            linhas.append(l)
            if l.startswith(tag + b" "):
                partes = l.split(b" ", 2)
                return (len(partes) > 1 and partes[1] == b"OK"), linhas

    def login(self, usuario, senha):
        def esc(x):
            return x.replace("\\", "\\\\").replace('"', '\\"')
        ok, _ = self.cmd("LOGIN", '"%s" "%s"' % (esc(usuario), esc(senha)))
        if not ok:
            raise Falha("Login IMAP recusado. Confira usuario/senha do servidor de recebimento.")

    def select(self, caixa="INBOX"):
        return self.cmd("SELECT", caixa)[0]

    def buscar(self, criterio):
        ok, linhas = self.cmd("UID SEARCH", criterio)
        ids = []
        for l in linhas:
            if b"SEARCH" in l[:16]:
                ids += [p for p in l.split()[2:] if p.isdigit()]
        return [i.decode() for i in ids]

    def pegar(self, uid):
        ok, linhas = self.cmd("UID FETCH", "%s (BODY.PEEK[HEADER] BODY.PEEK[TEXT]<0.4000>)" % uid)
        return b"\r\n".join(linhas).decode("latin-1", "replace")

    def sair(self):
        try:
            self.cmd("LOGOUT")
        except Exception:
            pass
        try:
            self.s.close()
        except Exception:
            pass


def imap_conf():
    c = cfg("imap", {}) or {}
    return {"host": c.get("host", ""), "porta": int(str(c.get("porta") or "993") or "993"),
            "usuario": c.get("usuario", ""), "senha": decifrar(c.get("senha_cif", "")), "ativo": c.get("ativo", "N")}


# ------------------------------------------------------------ supressao
def supressos():
    if "supr" not in _CACHE:
        _CACHE["supr"] = set(r["email"].strip().lower() for r in ler("supressao") if r.get("email"))
    return _CACHE["supr"]


def suprimir(email, motivo, campanha_k="", detalhe=""):
    e = str(email or "").strip().lower()
    if not e or e in supressos():
        return
    gravar("supressao", {"email": e, "motivo": motivo, "data_hora": agora_txt(), "campanha_k": campanha_k, "detalhe": limpa_txt(detalhe, 300)})
    supressos().add(e)


# ------------------------------------------------------------ renderizacao e rastreio
def _merge(txt, dest, uid, sig):
    desc = URL_RASTREIO + "&get=true&u=" + uid + "&s=" + sig
    out = str(txt or "")
    out = out.replace("%nome%", dest.get("nome", "") or "")
    out = out.replace("%email%", dest.get("email", "") or "")
    out = out.replace("%descadastro%", desc)
    for k, v in (dest.get("campos") or {}).items():
        out = out.replace("%" + str(k) + "%", str(v))
    return out


def _rastrear_links(html, uid, sig, links):
    def repl(m):
        href = m.group(2)
        if href[:4].lower() != "http" or "get=true" in href:
            return m.group(0)
        if href not in links:
            links.append(href)
        idx = links.index(href)
        novo = URL_RASTREIO + "&get=true&c=" + uid + "&s=" + sig + "&l=" + str(idx)
        return m.group(1) + novo + m.group(3)
    return re.sub(r'(href=["\'])(.*?)(["\'])', repl, html, flags=re.I)


def extrair_links(html):
    out = []
    for m in re.finditer(r'href=["\'](.*?)["\']', str(html or ""), flags=re.I):
        h = m.group(1)
        if h[:4].lower() == "http" and "get=true" not in h and h not in out:
            out.append(h)
    return out


def _pixel(uid, sig):
    return '<img src="' + URL_RASTREIO + "&get=true&e=" + uid + "&s=" + sig + '" width="1" height="1" alt="" style="display:none;max-height:0;overflow:hidden">'


def montar_email(camp, dest, s):
    uid = uid_novo()
    sig = sig_uid(uid)
    html = camp.get("_html", "")
    links = camp.setdefault("_links", extrair_links(html))
    html = _rastrear_links(html, uid, sig, links)
    opc = camp.get("_opc", {})
    if opc.get("rastrear_clique", True) is False:
        html = camp.get("_html", "")
    if opc.get("rodape_descadastro", True):
        desc = URL_RASTREIO + "&get=true&u=" + uid + "&s=" + sig
        html += ('<div style="margin-top:24px;padding-top:12px;border-top:1px solid #eee;color:#8a93a6;font:12px Arial,sans-serif">'
                 'Nao deseja mais receber estes e-mails? <a href="' + desc + '" style="color:#8a93a6">Descadastrar</a>.</div>')
    if opc.get("rastrear_abertura", True):
        html += _pixel(uid, sig)
    html = _merge(html, dest, uid, sig)
    texto = _merge(camp.get("_texto", "") or re.sub(r"<[^>]+>", " ", camp.get("_html", "")), dest, uid, sig)
    msg = MIMEMultipart("alternative")
    assunto = _merge(camp.get("assunto", ""), dest, uid, sig)
    msg["Subject"] = assunto
    de_fmt, de_end = remetente_fmt(s)
    msg["From"] = de_fmt
    msg["To"] = formataddr((dest.get("nome", "") or "", dest["email"]))
    rp = s.get("responder_para") or de_end
    msg["Reply-To"] = rp
    dominio = (de_end.split("@", 1)[-1] or "deskmail.local")
    mid = "<dm." + uid + "." + uid_novo()[:8] + "@" + dominio + ">"
    msg["Message-ID"] = mid
    msg["List-Unsubscribe"] = "<" + URL_RASTREIO + "&get=true&u=" + uid + "&s=" + sig + ">"
    msg.attach(MIMEText(texto, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    return uid, mid, de_end, msg


# ------------------------------------------------------------ campanhas: leitura auxiliar
def _camp(chave):
    regs = ler("campanhas", {}) if False else [r for r in ler("campanhas") if r["_k"] == str(chave)]
    if not regs:
        raise Falha("Campanha nao encontrada.")
    return regs[0]


def _camp_prep(c):
    c["_html"] = uz(c.get("html_z"), "") or ""
    c["_dest"] = uz(c.get("destinatarios_z"), []) or []
    c["_opc"] = uz(c.get("opcoes_json"), {}) or {}
    c["_tot"] = uz(c.get("totais_json"), {}) or {}
    return c


def _contar(campanha_k):
    envs = ler("envios", {"campanha_k": str(campanha_k)})
    t = {"enviados": 0, "erros": 0, "aberturas": 0, "cliques": 0, "respostas": 0, "bounces": 0, "descadastros": 0}
    for e in envs:
        if e.get("status") == "enviado":
            t["enviados"] += 1
        elif e.get("status") == "erro":
            t["erros"] += 1
        if e.get("aberto_em"):
            t["aberturas"] += 1
        if e.get("clicado_em"):
            t["cliques"] += 1
        if e.get("respondido_em"):
            t["respostas"] += 1
        if e.get("bounce_em"):
            t["bounces"] += 1
        if e.get("descadastro_em"):
            t["descadastros"] += 1
    return t, envs


# ------------------------------------------------------------ envio de um lote
def enviar_lote(camp):
    _camp_prep(camp)
    if camp.get("status") != "enviando":
        return {"enviou": 0, "fim": True}
    dest = camp["_dest"]
    cursor = int(str(camp.get("cursor") or "0") or "0")
    total = len(dest)
    if cursor >= total:
        gravar("campanhas", {"status": "concluida", "concluida_em": agora_txt()}, camp["_k"])
        return {"enviou": 0, "fim": True}
    s = smtp_conf()
    srv = smtp_abrir(s)
    camp["_links"] = extrair_links(camp["_html"])
    if not (camp.get("links_json") or "").strip():
        gravar("campanhas", {"links_json": z(camp["_links"])}, camp["_k"])
    enviados = 0
    i = cursor
    try:
        while i < total and enviados < LOTE and not tempo_esgotando(135):
            d = dest[i]
            i += 1
            em = str(d.get("email", "")).strip()
            if not email_ok(em):
                gravar("envios", {"uid": uid_novo(), "campanha_k": camp["_k"], "email": em, "nome": d.get("nome", ""),
                                  "status": "pulado", "erro": "e-mail invalido", "atualizado_em": agora_txt()})
                continue
            if em.lower() in supressos():
                gravar("envios", {"uid": uid_novo(), "campanha_k": camp["_k"], "email": em, "nome": d.get("nome", ""),
                                  "status": "pulado", "erro": "na lista de supressao", "atualizado_em": agora_txt()})
                continue
            uid, mid, de_end, msg = montar_email(camp, d, s)
            try:
                srv.sendmail(de_end, [em], msg.as_string())
                gravar("envios", {"uid": uid, "campanha_k": camp["_k"], "email": em, "nome": d.get("nome", ""),
                                  "status": "enviado", "msg_id": mid, "enviado_em": agora_txt(), "aberturas": "0", "cliques": "0", "atualizado_em": agora_txt()})
                enviados += 1
            except Exception as e:
                gravar("envios", {"uid": uid, "campanha_k": camp["_k"], "email": em, "nome": d.get("nome", ""),
                                  "status": "erro", "msg_id": mid, "erro": str(e)[:200], "atualizado_em": agora_txt()})
    finally:
        try:
            srv.quit()
        except Exception:
            pass
    fim = i >= total
    campos = {"cursor": str(i)}
    if fim:
        campos["status"] = "concluida"
        campos["concluida_em"] = agora_txt()
    gravar("campanhas", campos, camp["_k"])
    return {"enviou": enviados, "cursor": i, "total": total, "fim": fim}


# ------------------------------------------------------------ varredura IMAP
def varrer_imap(limite=120):
    ic = imap_conf()
    if ic["ativo"] != "S" or not (ic["host"] and ic["usuario"] and ic["senha"]):
        return {"lidos": 0, "respostas": 0, "bounces": 0, "pulado": "imap desligado"}
    est = cfg("imap_estado", {}) or {}
    ult = int(str(est.get("ultimo_uid") or "0") or "0")
    m = Imap(ic["host"], ic["porta"])
    r = {"lidos": 0, "respostas": 0, "bounces": 0}
    try:
        m.login(ic["usuario"], ic["senha"])
        m.select("INBOX")
        ids = m.buscar("UID %d:*" % (ult + 1)) if ult else m.buscar("ALL")
        ids = [i for i in ids if int(i) > ult]
        ids.sort(key=lambda x: int(x))
        maxu = ult
        for uid_imap in ids:
            if tempo_esgotando(limite):
                break
            bruto = m.pegar(uid_imap)
            maxu = max(maxu, int(uid_imap))
            r["lidos"] += 1
            tokens = re.findall(r"dm\.([0-9a-f]{12,16})\.", bruto)
            if not tokens:
                continue
            baixo = bruto.lower()
            ehbounce = ("mailer-daemon" in baixo or "postmaster@" in baixo or "delivery status notification" in baixo
                        or "undelivered mail" in baixo or "content-type: message/delivery-status" in baixo)
            for tk in set(tokens):
                regs = ler("envios", {"uid": tk})
                if not regs:
                    continue
                ev = regs[0]
                if ehbounce and not ev.get("bounce_em"):
                    gravar("envios", {"status": "bounce", "bounce_em": agora_txt(), "bounce_motivo": "retorno do servidor", "atualizado_em": agora_txt()}, ev["_k"])
                    suprimir(ev.get("email"), "bounce", ev.get("campanha_k"), "bounce detectado por IMAP")
                    r["bounces"] += 1
                elif (not ehbounce) and not ev.get("respondido_em"):
                    corpo = bruto.split("\r\n\r\n", 1)[-1]
                    trecho = re.sub(r"<[^>]+>", " ", corpo)
                    trecho = re.sub(r"\s+", " ", trecho)[:400]
                    gravar("envios", {"respondido_em": agora_txt(), "resposta": limpa_txt(trecho, 400), "atualizado_em": agora_txt()}, ev["_k"])
                    r["respostas"] += 1
        est["ultimo_uid"] = maxu
        cfg_set("imap_estado", est, "cron")
    finally:
        m.sair()
    return r


# ------------------------------------------------------------ acoes autenticadas
def a_sessao(u):
    s = cfg("smtp", {}) or {}
    ic = cfg("imap", {}) or {}
    camps = ler("campanhas")
    return resposta_ok(operador=u["op"], admin="S" if u["admin"] else "N",
                       smtp_ok="S" if (s.get("host") and s.get("usuario")) else "N",
                       imap_ok="S" if (ic.get("host") and ic.get("ativo") == "S") else "N",
                       remetente=s.get("remetente", ""),
                       campanhas=len(camps), templates=len(ler("templates")))


def a_cfg_ler(u):
    s = cfg("smtp", {}) or {}
    ic = cfg("imap", {}) or {}
    s = dict(s)
    s.pop("senha_cif", None)
    s["tem_senha"] = "S" if (cfg("smtp", {}) or {}).get("senha_cif") else "N"
    ic = dict(ic)
    ic.pop("senha_cif", None)
    ic["tem_senha"] = "S" if (cfg("imap", {}) or {}).get("senha_cif") else "N"
    return resposta_ok(smtp=s, imap=ic)


def a_cfg_salvar(u):
    tipo = B.get("tipo")
    if tipo == "smtp":
        atual = cfg("smtp", {}) or {}
        novo = {"host": str(B.get("host", "")).strip(), "porta": str(B.get("porta", "") or "587"),
                "seguranca": B.get("seguranca", "starttls"), "usuario": str(B.get("usuario", "")).strip(),
                "remetente": str(B.get("remetente", "")).strip(), "nome_remetente": str(B.get("nome_remetente", "")).strip(),
                "responder_para": str(B.get("responder_para", "")).strip()}
        pw = B.get("senha")
        novo["senha_cif"] = cifrar(pw) if pw else atual.get("senha_cif", "")
        cfg_set("smtp", novo, u["op"])
    elif tipo == "imap":
        atual = cfg("imap", {}) or {}
        novo = {"host": str(B.get("host", "")).strip(), "porta": str(B.get("porta", "") or "993"),
                "usuario": str(B.get("usuario", "")).strip(), "ativo": "S" if B.get("ativo") in ("S", True, "true", "on") else "N"}
        pw = B.get("senha")
        novo["senha_cif"] = cifrar(pw) if pw else atual.get("senha_cif", "")
        cfg_set("imap", novo, u["op"])
    else:
        raise Falha("Tipo de configuracao invalido.")
    return a_cfg_ler(u)


def a_smtp_testar(u):
    s = smtp_conf()
    srv = smtp_abrir(s)
    enviado = ""
    try:
        if B.get("enviar_para"):
            dest = str(B.get("enviar_para")).strip()
            if not email_ok(dest):
                raise Falha("E-mail de teste invalido.")
            de_fmt, de_end = remetente_fmt(s)
            msg = MIMEMultipart("alternative")
            msg["Subject"] = "DeskMail - teste de envio"
            msg["From"] = de_fmt
            msg["To"] = dest
            msg.attach(MIMEText("Teste de configuracao do DeskMail. Se voce recebeu, o SMTP esta funcionando.", "plain", "utf-8"))
            srv.sendmail(de_end, [dest], msg.as_string())
            enviado = dest
    finally:
        try:
            srv.quit()
        except Exception:
            pass
    return resposta_ok(conectou="S", enviado=enviado)


def a_imap_testar(u):
    ic = imap_conf()
    if not (ic["host"] and ic["usuario"] and ic["senha"]):
        raise Falha("Preencha host, usuario e senha do IMAP.")
    m = Imap(ic["host"], ic["porta"])
    try:
        m.login(ic["usuario"], ic["senha"])
        ok = m.select("INBOX")
    finally:
        m.sair()
    return resposta_ok(conectou="S", caixa_ok="S" if ok else "N")


def a_template_listar(u):
    out = []
    for t in ler("templates"):
        out.append({"_k": t["_k"], "nome": t.get("nome", ""), "assunto": t.get("assunto", ""),
                    "atualizado_em": t.get("atualizado_em", ""), "ativo": t.get("ativo", "S"),
                    "html": uz(t.get("html_z"), "") or "", "texto": uz(t.get("texto_z"), "") or ""})
    return resposta_ok(templates=out)


def a_template_salvar(u):
    nome = str(B.get("nome", "")).strip()
    if not nome:
        raise Falha("De um nome ao template.")
    d = {"nome": nome, "assunto": str(B.get("assunto", "")), "html_z": z(B.get("html", "") or ""),
         "texto_z": z(B.get("texto", "") or ""), "atualizado_em": agora_txt(), "atualizado_por": u["op"], "ativo": "S"}
    k = gravar("templates", d, B.get("chave") or "")
    return resposta_ok(chave=k)


def a_template_apagar(u):
    if not B.get("chave"):
        raise Falha("Template nao informado.")
    apagar("templates", B.get("chave"))
    return resposta_ok()


def _parse_destinatarios(bruto, lista):
    out = []
    vistos = set()
    linhas = []
    if isinstance(lista, list):
        for x in lista:
            if isinstance(x, dict):
                linhas.append((x.get("email", ""), x.get("nome", ""), x.get("campos", {})))
            else:
                linhas.append((str(x), "", {}))
    for ln in str(bruto or "").replace(";", "\n").replace(",", "\n").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        m = re.match(r"^(.*?)[<\s]+([^<>\s]+@[^<>\s]+)>?\s*$", ln)
        if m and m.group(1).strip():
            linhas.append((m.group(2), m.group(1).strip().strip('"'), {}))
        else:
            e = re.sub(r"[<>]", "", ln).strip()
            linhas.append((e, "", {}))
    for em, nome, campos in linhas:
        em = str(em or "").strip()
        chave = em.lower()
        if not email_ok(em) or chave in vistos:
            continue
        vistos.add(chave)
        out.append({"email": em, "nome": nome or "", "campos": campos or {}})
    return out


def a_campanha_listar(u):
    out = []
    for c in ler("campanhas"):
        dest = uz(c.get("destinatarios_z"), []) or []
        out.append({"_k": c["_k"], "nome": c.get("nome", ""), "assunto": c.get("assunto", ""), "status": c.get("status", "rascunho"),
                    "destinatarios": len(dest), "cursor": c.get("cursor", "0"), "criada_em": c.get("criada_em", ""),
                    "agendada_para": c.get("agendada_para", ""), "concluida_em": c.get("concluida_em", "")})
    out.sort(key=lambda x: x.get("criada_em", ""), reverse=True)
    return resposta_ok(campanhas=out)


def a_campanha_ler(u):
    c = _camp(B.get("chave"))
    _camp_prep(c)
    return resposta_ok(campanha={"_k": c["_k"], "nome": c.get("nome", ""), "assunto": c.get("assunto", ""), "status": c.get("status", "rascunho"),
                                 "html": c["_html"], "destinatarios": c["_dest"], "opcoes": c["_opc"], "cursor": c.get("cursor", "0"),
                                 "agendada_para": c.get("agendada_para", "")})


def a_campanha_salvar(u):
    nome = str(B.get("nome", "")).strip()
    if not nome:
        raise Falha("De um nome a campanha.")
    dest = _parse_destinatarios(B.get("destinatarios_texto", ""), B.get("destinatarios"))
    opc = B.get("opcoes") or {}
    d = {"nome": nome, "template_k": B.get("template_k", ""), "assunto": str(B.get("assunto", "")),
         "html_z": z(B.get("html", "") or ""), "destinatarios_z": z(dest), "opcoes_json": z(opc),
         "agendada_para": str(B.get("agendada_para", "")).strip()}
    chave = B.get("chave") or ""
    if not chave:
        d["status"] = "rascunho"
        d["criada_por"] = u["op"]
        d["criada_em"] = agora_txt()
        d["cursor"] = "0"
    k = gravar("campanhas", d, chave)
    return resposta_ok(chave=k, destinatarios=len(dest))


def a_campanha_apagar(u):
    c = _camp(B.get("chave"))
    if c.get("status") == "enviando":
        raise Falha("Pause a campanha antes de apagar.")
    for e in ler("envios", {"campanha_k": c["_k"]}):
        apagar("envios", e["_k"])
    apagar("campanhas", c["_k"])
    return resposta_ok()


def a_campanha_iniciar(u):
    c = _camp(B.get("chave"))
    _camp_prep(c)
    if not c["_dest"]:
        raise Falha("A campanha nao tem destinatarios.")
    if not (cfg("smtp", {}) or {}).get("host"):
        raise Falha("Configure o SMTP antes de enviar.")
    if c.get("status") in ("enviando",):
        raise Falha("A campanha ja esta enviando.")
    quando = str(B.get("agendada_para", "")).strip()
    if quando:
        gravar("campanhas", {"status": "agendada", "agendada_para": quando}, c["_k"])
        return resposta_ok(status="agendada", agendada_para=quando)
    gravar("campanhas", {"status": "enviando", "iniciada_em": agora_txt()}, c["_k"])
    c["status"] = "enviando"
    res = enviar_lote(c)
    return resposta_ok(status="enviando" if not res.get("fim") else "concluida", lote=res)


def a_campanha_pausar(u):
    c = _camp(B.get("chave"))
    if c.get("status") not in ("enviando", "agendada"):
        raise Falha("So da para pausar uma campanha em envio ou agendada.")
    gravar("campanhas", {"status": "pausada"}, c["_k"])
    return resposta_ok(status="pausada")


def a_campanha_retomar(u):
    c = _camp(B.get("chave"))
    if c.get("status") != "pausada":
        raise Falha("A campanha nao esta pausada.")
    gravar("campanhas", {"status": "enviando"}, c["_k"])
    _camp_prep(c)
    c["status"] = "enviando"
    res = enviar_lote(c)
    return resposta_ok(status="enviando" if not res.get("fim") else "concluida", lote=res)


def a_campanha_cancelar(u):
    c = _camp(B.get("chave"))
    gravar("campanhas", {"status": "cancelada"}, c["_k"])
    return resposta_ok(status="cancelada")


def a_campanha_enviar_agora(u):
    c = _camp(B.get("chave"))
    _camp_prep(c)
    if c.get("status") == "agendada":
        gravar("campanhas", {"status": "enviando", "iniciada_em": agora_txt()}, c["_k"])
        c["status"] = "enviando"
    if c.get("status") != "enviando":
        raise Falha("Inicie a campanha primeiro.")
    res = enviar_lote(c)
    return resposta_ok(lote=res)


def a_monitor(u):
    chave = B.get("chave")
    if chave:
        c = _camp(chave)
        t, envs = _contar(chave)
        gravar("campanhas", {"totais_json": z(t)}, chave)
        envs.sort(key=lambda x: x.get("enviado_em", "") or x.get("atualizado_em", ""), reverse=True)
        linhas = [{"email": e.get("email"), "nome": e.get("nome"), "status": e.get("status"),
                   "enviado_em": e.get("enviado_em"), "aberto_em": e.get("aberto_em"), "aberturas": e.get("aberturas"),
                   "clicado_em": e.get("clicado_em"), "cliques": e.get("cliques"), "respondido_em": e.get("respondido_em"),
                   "resposta": e.get("resposta"), "bounce_em": e.get("bounce_em"), "descadastro_em": e.get("descadastro_em"),
                   "erro": e.get("erro")} for e in envs[:500]]
        return resposta_ok(campanha={"_k": c["_k"], "nome": c.get("nome"), "status": c.get("status"),
                                     "destinatarios": len(uz(c.get("destinatarios_z"), []) or []), "cursor": c.get("cursor", "0")},
                           totais=t, envios=linhas)
    resumo = []
    for c in ler("campanhas"):
        t, _ = _contar(c["_k"])
        resumo.append({"_k": c["_k"], "nome": c.get("nome"), "status": c.get("status"), "totais": t,
                       "destinatarios": len(uz(c.get("destinatarios_z"), []) or [])})
    return resposta_ok(resumo=resumo)


def a_supressao_listar(u):
    return resposta_ok(lista=[{"_k": r["_k"], "email": r.get("email"), "motivo": r.get("motivo"), "data_hora": r.get("data_hora")} for r in ler("supressao")])


def a_supressao_add(u):
    em = str(B.get("email", "")).strip()
    if not email_ok(em):
        raise Falha("E-mail invalido.")
    suprimir(em, "manual", "", "adicionado manualmente")
    return resposta_ok()


def a_supressao_remover(u):
    if B.get("chave"):
        apagar("supressao", B.get("chave"))
    return resposta_ok()


def a_cron(_u):
    chave = str(B.get("chave") or "")
    if not hmac.compare_digest(chave, hmac_interno("cron")):
        raise Falha("Acesso negado.")
    enviados = 0
    detalhes = []
    for c in ler("campanhas"):
        if tempo_esgotando(120):
            break
        st = c.get("status")
        if st == "agendada":
            quando = str(c.get("agendada_para") or "").strip()
            if quando and quando.replace("T", " ") > agora_txt():
                continue
            gravar("campanhas", {"status": "enviando", "iniciada_em": agora_txt()}, c["_k"])
            c["status"] = "enviando"
            st = "enviando"
        if st == "enviando":
            res = enviar_lote(c)
            enviados += res.get("enviou", 0)
            detalhes.append({"campanha": c.get("nome"), "lote": res})
    imap = {}
    try:
        if not tempo_esgotando(120):
            imap = varrer_imap()
    except Exception as e:
        imap = {"erro": str(e)[:120]}
    return resposta_ok(enviados=enviados, campanhas=detalhes, imap=imap)


ACOES = {"sessao": a_sessao, "cfg_ler": a_cfg_ler, "cfg_salvar": a_cfg_salvar, "smtp_testar": a_smtp_testar, "imap_testar": a_imap_testar,
         "template_listar": a_template_listar, "template_salvar": a_template_salvar, "template_apagar": a_template_apagar,
         "campanha_listar": a_campanha_listar, "campanha_ler": a_campanha_ler, "campanha_salvar": a_campanha_salvar, "campanha_apagar": a_campanha_apagar,
         "campanha_iniciar": a_campanha_iniciar, "campanha_pausar": a_campanha_pausar, "campanha_retomar": a_campanha_retomar,
         "campanha_cancelar": a_campanha_cancelar, "campanha_enviar_agora": a_campanha_enviar_agora, "monitor": a_monitor,
         "supressao_listar": a_supressao_listar, "supressao_add": a_supressao_add, "supressao_remover": a_supressao_remover}


def principal():
    acao = str(B.get("acao") or "").strip()
    if acao == "cron":
        return a_cron(None)
    fn = ACOES.get(acao)
    if not fn:
        raise Falha("Acao desconhecida: " + acao)
    u = operador_atual()
    return fn(u)
