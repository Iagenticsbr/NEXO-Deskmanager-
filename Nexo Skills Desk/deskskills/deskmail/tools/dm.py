# -*- coding: utf-8 -*-
"""Conexao com o ambiente Desk Manager para o projeto DeskMail (copia do dm.py do NexoSpend NF).
Le as chaves de maestro-desk-manager/.env (nunca imprime segredos).
Uso: from dm import Amb; A = Amb(); A.lista("/Maestro")"""
import os, sys, json, base64, urllib.parse, time, datetime
import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_DIR = os.path.join(os.path.dirname(RAIZ), "maestro-desk-manager")
BK = os.path.join(RAIZ, "backups")


def _amb_escolhido():
    """Ambiente alvo: --amb=hmg na linha de comando ou DM_AMB=hmg; padrao iagentics (producao)."""
    for a in sys.argv[1:]:
        if a.startswith("--amb="):
            return a.split("=", 1)[1].strip().lower()
    return (os.environ.get("DM_AMB") or "iagentics").strip().lower()


AMB = _amb_escolhido()
_SUF = "" if AMB == "iagentics" else "." + AMB
# cada ambiente tem o seu estado (chaves dos objetos) e o seu segredo HMAC
ESTADO = os.path.join(RAIZ, "estado%s.json" % _SUF)  # chaves criadas (nao contem segredos de API)
SEGREDOS = os.path.join(RAIZ, ".segredos%s.json" % _SUF)  # segredos HMAC do app (fora do git)


def carregar(caminho, padrao=None):
    if os.path.exists(caminho):
        return json.load(open(caminho, encoding="utf-8"))
    return {} if padrao is None else padrao


def salvar(caminho, obj):
    json.dump(obj, open(caminho, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


class Amb:
    def __init__(self, nome=None):
        nome = nome or AMB
        env = {}
        arq = os.path.join(ENV_DIR, ".env" if nome == "iagentics" else ".env." + nome)
        # .env do iagentics foi sobrescrito em 16/10 03:13; usa a copia recuperada do backup se o original nao tiver as chaves
        if nome == "iagentics" and "DESKMANAGER_PREFIXO" not in open(arq, encoding="utf-8", errors="replace").read():
            arq = os.path.join(ENV_DIR, ".env.recuperado")
        for line in open(arq, encoding="utf-8"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                env[k] = v
        self.nome = nome
        self.prefixo = env["DESKMANAGER_PREFIXO"].strip().lower()
        self._op, self._amb = env["DESKMANAGER_OPERADOR_KEY"], env["DESKMANAGER_AMBIENTE_KEY"]
        self.host = "https://%s.desk.ms" % self.prefixo
        self.tok = None

    def login(self):
        r = requests.post("https://api.desk.ms/Login/autenticar",
                          headers={"Authorization": self._op, "Content-Type": "application/json"},
                          json={"PublicKey": self._amb}, timeout=40)
        j = r.json()
        self.tok = j if isinstance(j, str) else (j.get("access_token") or j.get("token") or "")
        assert self.tok and " " not in self.tok, "login falhou"
        return self.tok

    def raw(self, metodo, caminho, form, timeout=90):
        if not self.tok:
            self.login()
        corpo = form if isinstance(form, str) else urllib.parse.urlencode(form)
        r = requests.request(metodo, self.host + caminho, data=corpo.encode("utf-8"), timeout=timeout,
                             headers={"Authorization": self.tok,
                                      "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                                      "X-Requested-With": "XMLHttpRequest"})
        return r.status_code, r.text

    def post(self, caminho, dados, **extra):
        f = {"Dados": json.dumps(dados, ensure_ascii=False)}
        f.update(extra)
        c, t = self.raw("POST", caminho, f)
        return json.loads(t)

    def um(self, caminho, chave):
        c, t = self.raw("POST", caminho, {"Chave": str(chave), "OrigemID": "", "App": "Panel"})
        return json.loads(t)

    def lista(self, caminho, campo="Nome"):
        vistos = {}
        for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
                  [{"Coluna": campo, "Direcao": "true"}], [{"Coluna": campo, "Direcao": "false"}]):
            r = self.post(caminho + "/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false")
            for x in r.get("root") or []:
                vistos[str(x.get("Chave"))] = x
        return list(vistos.values())

    # ---- dados de Tables (api.desk.ms, JSON) ----
    def H(self):
        if not self.tok:
            self.login()
        return {"Authorization": self.tok, "Content-Type": "application/json"}

    def rows(self, tid, q="", filtro=None):
        corpo = {"Pesquisa": q, "Ativo": "1"}
        if filtro:
            corpo["Filtro"] = filtro
        r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=self.H(), json=corpo, timeout=60)
        return (r.json() or {}).get("root") or []

    def put_row(self, tid, row):
        r = requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers=self.H(), json={"TTableMaestro": row}, timeout=60)
        return r.status_code, r.text

    def del_row(self, tid, chave):
        r = requests.delete("https://api.desk.ms/TablesMaestro%d" % tid, headers=self.H(), json={"Chave": str(chave)}, timeout=60)
        return r.status_code, r.text

    # ---- Maestro ----
    def pull(self, chave):
        d = self.post("/Maestro", {"Chave": str(chave)}, Origem="Construtor", App="Ticket")
        return d, json.loads(d["TMaestro"]["Fluxo"] or "{}")

    def backup(self, chave, d, tag):
        ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
        p = os.path.join(BK, "%s-%s-%s" % (tag, chave, ts))
        os.makedirs(p, exist_ok=True)
        json.dump(d, open(os.path.join(p, "maestro-%s.json" % chave), "w", encoding="utf-8"), ensure_ascii=False)
        return p

    def put_fluxo(self, chave, fluxo):
        fjson = json.dumps(fluxo, ensure_ascii=False)
        enc = urllib.parse.quote(fjson, safe="")
        assert "+" not in enc
        fb64 = base64.b64encode(enc.encode()).decode()
        dados = json.dumps({"TMaestro": {"Chave": str(chave), "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
        corpo = "Dados=" + urllib.parse.quote(dados, safe="") + "&Menu=FluxoMConstrutor&App=Ticket"
        ult = None
        for t in range(30):
            try:
                c, txt = self.raw("PUT", "/Maestro", corpo, timeout=120)
                ult = (c, txt[:200])
            except requests.exceptions.RequestException as e:
                c = 0
                ult = (0, str(e)[:120])
            if c == 200:
                time.sleep(2)
                return len(corpo)
            time.sleep(1 + t * 0.5)
        raise RuntimeError("PUT do fluxo falhou: %r" % (ult,))

    def criar_maestro(self, nome, desc):
        ex = [m for m in self.lista("/Maestro") if m.get("Nome") == nome]
        if ex:
            return str(ex[0]["Chave"])
        dados = {"TMaestro": {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "", "Nome": nome,
                              "Descricao": desc, "PermPerf": [""]}, "TMaestroConstante": []}
        c, resp = self.raw("PUT", "/Maestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False), safe="") + "&Menu=Maestro&App=Panel")
        import re
        return re.search(r"(\d+)\s*$", resp.strip()).group(1)
