# -*- coding: utf-8 -*-
"""Sandbox OFFLINE do DeskMail: roda o MESMO codigo montado (deploy.montar_python) com Tables em memoria,
SMTP e IMAP simulados. Nada vai para o Desk nem para a internet.
Uso: python tools/sandbox.py"""
import os, sys, json, re, base64, zlib, time, types, hmac, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import requests as _req_real
import deploy
from dm import RAIZ, ESTADO, carregar


class Resp:
    def __init__(self, status=200, obj=None, text=None):
        self.status_code = status
        self._obj = obj
        self.content = b"x" * 10
        self.headers = {}
        self.text = text if text is not None else json.dumps(obj, ensure_ascii=False)

    def json(self):
        return self._obj if self._obj is not None else json.loads(self.text)


class FakeSMTP:
    enviados = []
    falhar = [False]

    def __init__(self, host, porta, timeout=0):
        self.host, self.porta = host, porta

    def ehlo(self, *a):
        return 250, b"ok"

    def starttls(self, *a, **k):
        return 220, b"ok"

    def login(self, u, p):
        if not u or not p:
            raise Exception("auth falhou")
        return 235, b"ok"

    def sendmail(self, de, para, msg):
        if FakeSMTP.falhar[0]:
            raise Exception("550 recusado (simulado)")
        FakeSMTP.enviados.append({"de": de, "para": para, "msg": msg})
        return {}

    def quit(self):
        return 221, b"ok"


class FakeIMAPSock:
    """Responde comandos IMAP minimos para testar varrer_imap. Uma mensagem de resposta e uma de bounce."""
    def __init__(self, uid_resp, uid_bounce):
        self.inbuf = b""
        self.n = 0
        dom = "deskmail.local"
        self.msgs = {
            "11": "From: cliente@ex.com\r\nSubject: Re: oferta\r\nIn-Reply-To: <dm.%s.aaaa@%s>\r\n\r\nTenho interesse, podemos conversar?" % (uid_resp, dom),
            "12": "From: MAILER-DAEMON@mx.google.com\r\nSubject: Undelivered Mail Returned to Sender\r\nContent-Type: message/delivery-status\r\n\r\nYour message to x could not be delivered. Original-Message-ID: <dm.%s.bbbb@%s>" % (uid_bounce, dom),
        }
        self._feed(b"* OK IMAP pronto\r\n")

    def _feed(self, b):
        self.inbuf += b

    def settimeout(self, t):
        pass

    def sendall(self, data):
        linha = data.decode("utf-8", "replace").strip()
        tag, _, resto = linha.partition(" ")
        cmd = resto.split(" ", 1)[0].upper() if resto else ""
        arg = resto.split(" ", 1)[1] if " " in resto else ""
        if cmd == "LOGIN":
            self._feed((tag + " OK logado\r\n").encode())
        elif cmd == "SELECT":
            self._feed(b"* 2 EXISTS\r\n" + (tag + " OK selecionado\r\n").encode())
        elif cmd == "UID" and arg.upper().startswith("SEARCH"):
            self._feed(b"* SEARCH 11 12\r\n" + (tag + " OK\r\n").encode())
        elif cmd == "UID" and arg.upper().startswith("FETCH"):
            uid = arg.split()[1]
            corpo = self.msgs.get(uid, "")
            lit = corpo.encode("utf-8")
            self._feed(("* 1 FETCH (UID " + uid + " BODY[HEADER] {%d}\r\n" % len(lit)).encode() + lit + b")\r\n" + (tag + " OK\r\n").encode())
        elif cmd == "LOGOUT":
            self._feed(b"* BYE\r\n" + (tag + " OK\r\n").encode())
        else:
            self._feed((tag + " OK\r\n").encode())

    def recv(self, n):
        if not self.inbuf:
            return b""
        out, self.inbuf = self.inbuf[:n], self.inbuf[n:]
        return out

    def close(self):
        pass


class Sandbox:
    def __init__(self):
        self.st = carregar(ESTADO)
        self.tabs = {}
        self.seq = 1000
        self.secret = "segredo-sandbox-" + "0" * 48
        self.urls = {"interface": "https://sb.local/i", "api": "https://sb.local/api", "rastreio": "https://sb.local/r?get=true"}
        dm = {"tables": dict((k, {"tid": v["tid"], "titulo": v["titulo"], "cols": v["cols"]}) for k, v in self.st["tables"].items()),
              "segredo": self.secret, "urls": self.urls}
        self.dm_b64 = base64.b64encode(zlib.compress(json.dumps(dm, ensure_ascii=False).encode("utf-8"), 9)).decode("ascii")
        for v in self.st["tables"].values():
            self.tabs[v["tid"]] = {}
        self.codigo = {}
        self.fake_sock = None
        self.fakereq = types.ModuleType("requests")
        self.fakereq.post = lambda u, **k: self._http("POST", u, **k)
        self.fakereq.put = lambda u, **k: self._http("PUT", u, **k)
        self.fakereq.get = lambda u, **k: self._http("GET", u, **k)
        self.fakereq.delete = lambda u, **k: self._http("DELETE", u, **k)
        self.fakereq.request = lambda m, u, **k: self._http(m, u, **k)
        self.fakereq.exceptions = _req_real.exceptions

    def _tid(self, url):
        m = re.search(r"TablesMaestro(\d+)", url)
        return int(m.group(1)) if m else None

    def _http(self, metodo, url, **k):
        tid = self._tid(url)
        if tid is not None:
            tab = self.tabs.setdefault(tid, {})
            if metodo == "POST" and url.endswith("/lista"):
                return Resp(obj={"root": list(tab.values()), "total": len(tab)})
            if metodo == "PUT":
                row = (k.get("json") or {}).get("TTableMaestro") or {}
                ch = str(row.get("Chave") or "")
                if not ch:
                    self.seq += 1
                    ch = "%06d" % self.seq
                    row = dict(row)
                    row["Chave"] = ch
                    tab[ch] = row
                else:
                    tab.setdefault(ch, {"Chave": ch})
                    tab[ch].update(row)
                return Resp(text='"' + ch + '"')
            if metodo == "DELETE":
                ch = str((k.get("json") or {}).get("Chave") or "")
                tab.pop(ch, None)
                return Resp(obj={"ok": "S"})
        if "/Operadores" in url:
            return Resp(obj={"TOperador": {"Admin": "S"}})
        return Resp(obj={})

    def code(self, modulo):
        if modulo not in self.codigo:
            self.codigo[modulo] = deploy.montar_python(modulo, self.dm_b64, {"__URL_RASTREIO__": self.urls["rastreio"], "__PAGINA_Z__": ""})
        return self.codigo[modulo]

    def ticket(self, op="4", perfil="4"):
        m = "%s|%s|%d" % (op, perfil, int(time.time()) + 3600)
        return m + "|" + hmac.new(self.secret.encode(), m.encode(), hashlib.sha256).hexdigest()

    def chamar(self, modulo, corpo, com_ticket=True):
        corpo = dict(corpo)
        if com_ticket and "ticket" not in corpo:
            corpo["ticket"] = self.ticket()
        g = {"memoria": {"BEGIN_init": corpo, "PARSE_Authorization": {"Authorization": "tok-sandbox"}}}
        import smtplib as _sm_real, socket as _so_real, ssl as _ssl_real
        fake_smtp = types.ModuleType("smtplib")
        fake_smtp.SMTP = FakeSMTP
        fake_smtp.SMTP_SSL = FakeSMTP
        fake_socket = types.ModuleType("socket")
        fake_socket.create_connection = lambda addr, timeout=0: self.fake_sock
        fake_ssl = types.ModuleType("ssl")

        class _Ctx:
            def wrap_socket(self, s, server_hostname=None):
                return s
        fake_ssl.create_default_context = lambda: _Ctx()
        sysmod = sys.modules
        bak = {m: sysmod.get(m) for m in ("requests", "smtplib", "socket", "ssl")}
        sysmod["requests"] = self.fakereq
        sysmod["smtplib"] = fake_smtp
        sysmod["socket"] = fake_socket
        sysmod["ssl"] = fake_ssl
        try:
            exec(self.code(modulo).split("\n", 1)[1], g)
        finally:
            for m, v in bak.items():
                if v is not None:
                    sysmod[m] = v
        return g["resultado"]
