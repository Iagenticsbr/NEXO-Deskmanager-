# -*- coding: utf-8 -*-
"""Conexao com um ambiente Desk qualquer a partir de um arquivo .env.<nome> (ex.: .env.hmg). Nao imprime segredos.
Uso: from r23_env import Amb; A = Amb("hmg"); A.post("/Maestro/lista", {...}); A.pull(chave)"""
import os, json, base64, urllib.parse, time, datetime
import requests
BASE = r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager"
BK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")

class Amb:
    def __init__(self, nome):
        env = {}
        for line in open(os.path.join(BASE, ".env" if nome == "iagentics" else ".env." + nome), encoding="utf-8"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1); env[k] = v
        self.nome = nome
        self.prefixo = env["DESKMANAGER_PREFIXO"].strip().lower()
        self._op, self._amb = env["DESKMANAGER_OPERADOR_KEY"], env["DESKMANAGER_AMBIENTE_KEY"]
        self.host = "https://%s.desk.ms" % self.prefixo
        self.tok = None

    def login(self):
        r = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": self._op, "Content-Type": "application/json"}, json={"PublicKey": self._amb}, timeout=40)
        j = r.json()
        self.tok = j if isinstance(j, str) else (j.get("access_token") or j.get("token") or "")
        assert self.tok and " " not in self.tok, "login falhou: %r" % str(j)[:80]
        return self.tok

    def raw(self, metodo, caminho, form, timeout=90):
        if not self.tok:
            self.login()
        corpo = form if isinstance(form, str) else urllib.parse.urlencode(form)
        r = requests.request(metodo, self.host + caminho, data=corpo.encode("utf-8"), timeout=timeout,
                             headers={"Authorization": self.tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"})
        return r.status_code, r.text

    def post(self, caminho, dados, **extra):
        f = {"Dados": json.dumps(dados, ensure_ascii=False)}; f.update(extra)
        c, t = self.raw("POST", caminho, f)
        return json.loads(t)

    def um(self, caminho, chave):
        c, t = self.raw("POST", caminho, {"Chave": str(chave), "OrigemID": "", "App": "Panel"})
        return json.loads(t)

    def lista(self, caminho, campo="Nome"):
        vistos = {}
        for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}]):
            r = self.post(caminho + "/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false")
            for x in r.get("root") or []:
                vistos[str(x.get("Chave"))] = x
        return list(vistos.values())

    def pull(self, chave):
        d = self.post("/Maestro", {"Chave": str(chave)}, Origem="Construtor", App="Ticket")
        return d, json.loads(d["TMaestro"]["Fluxo"] or "{}")

    def backup(self, chave, d, tag):
        ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
        p = os.path.join(BK, "%s-%s-%s-%s" % (tag, self.prefixo, chave, ts)); os.makedirs(p, exist_ok=True)
        json.dump(d, open(os.path.join(p, "maestro-%s-pre.json" % chave), "w", encoding="utf-8"), ensure_ascii=False)
        return p

    def put_fluxo(self, chave, fluxo):
        fjson = json.dumps(fluxo, ensure_ascii=False)
        fb64 = base64.b64encode(urllib.parse.quote(fjson, safe="").encode()).decode()
        dados = json.dumps({"TMaestro": {"Chave": str(chave), "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
        corpo = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
        for t in range(40):
            try:
                c, txt = self.raw("PUT", "/Maestro", corpo, timeout=120)
            except requests.exceptions.RequestException:
                c = 0  # a plataforma derruba a conexao (413/EOF) de vez em quando: tenta de novo
            if c == 200:
                time.sleep(2); return len(fb64)
            time.sleep(1 + t * 0.5)
        raise RuntimeError("PUT falhou")
