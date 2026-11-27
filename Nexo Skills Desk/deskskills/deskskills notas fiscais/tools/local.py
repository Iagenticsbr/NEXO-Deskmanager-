# -*- coding: utf-8 -*-
"""Executa LOCALMENTE o codigo montado de um Maestro (o mesmo que vai para a plataforma), com o token real.
Uso em scripts: from local import Local; L = Local(); L.chamar("api", {"acao": "sessao"}, op="4", perfil="4")"""
import os, sys, json, time, base64, hmac, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deploy
from dm import Amb, ESTADO, SEGREDOS, carregar


class Local:
    def __init__(self):
        self.st, self.sg = carregar(ESTADO), carregar(SEGREDOS)
        self.A = Amb(); self.A.login()
        urls, email = {}, ""
        for k, ch in self.st["maestros"].items():
            d, f = self.A.pull(ch)
            urls[k] = d["TMaestro"]["Token"]
            if k == "recebimento":
                email = d["TMaestro"].get("TokenEmail") or ""
        self.urls = urls
        nx = {"tables": self.st["tables"], "segredo": self.sg["segredo"], "urls": urls, "email_recebimento": email}
        self.nx_b64 = base64.b64encode(json.dumps(nx, ensure_ascii=False).encode()).decode()
        self.codigo = {}

    def ticket(self, op="4", perfil="4", exp=None):
        m = "%s|%s|%d" % (op, perfil, exp or int(time.time()) + 3600)
        return m + "|" + hmac.new(self.sg["segredo"].encode(), m.encode(), hashlib.sha256).hexdigest()

    def code(self, modulo):
        if modulo not in self.codigo:
            ac = deploy.ACOES_LEITURA if modulo == "api" else (deploy.ACOES_DECISAO if modulo == "decisoes" else None)
            extra = {"__PAGINA_Z__": ""} if modulo == "interface" else None
            self.codigo[modulo] = deploy.montar_python(modulo, self.nx_b64, extra, ac)
        return self.codigo[modulo]

    def chamar(self, modulo, corpo, op="4", perfil="4", sem_ticket=False):
        corpo = dict(corpo)
        if not sem_ticket and "ticket" not in corpo:
            corpo["ticket"] = self.ticket(op, perfil)
        g = {"memoria": {"BEGIN_init": corpo, "PARSE_Authorization": {"Authorization": self.A.tok}}}
        exec(self.code(modulo).split("\n", 1)[1], g)
        return g["resultado"]
