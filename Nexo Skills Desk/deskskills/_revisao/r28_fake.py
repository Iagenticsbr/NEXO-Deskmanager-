# -*- coding: utf-8 -*-
"""R28: Desk falsa em memoria para os testes da pesquisa: Table 21 + execucao do bloco real do 8784 e do agente real.
Nada aqui fala com a Desk de verdade."""
import os, sys, json, time, base64, hmac, hashlib, types, copy
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import r28_deploy as R

NX_SECRET = "s" * 48


class Resp:
    def __init__(self, obj, code=200):
        self.status_code = code; self._o = obj; self.text = json.dumps(obj, ensure_ascii=False)
    def json(self):
        return copy.deepcopy(self._o)


class Desk:
    def __init__(self, t21=None):
        self.t21 = list(t21 or []); self.seq = 1000; self.puts = []
    def _rows(self, url):
        if "TablesMaestro21" in url:
            return self.t21
        return []
    def post(self, url, headers=None, json=None, data=None, timeout=None, **k):
        if url.endswith("/lista") and "api.desk.ms/TablesMaestro" in url:
            q = str((json or {}).get("Pesquisa") or "")
            rs = [x for x in self._rows(url) if not q or q in __import__("json").dumps(x, ensure_ascii=False)]
            return Resp({"root": rs, "total": len(rs)})
        return Resp({"root": [], "total": 0})
    def put(self, url, headers=None, json=None, timeout=None, **k):
        assert "TablesMaestro21" in url, "gravacao fora da Table 21: " + url
        row = dict(json["TTableMaestro"]); self.seq += 1; row["Chave"] = str(self.seq)
        self.t21.append(row); self.puts.append(row)
        return Resp(str(self.seq))
    def get(self, url, **k):
        return Resp({})
    def request(self, m, url, **k):
        return self.put(url, **k) if m.upper() == "PUT" else self.post(url, **k)
    def modulo(self):
        m = types.ModuleType("requests"); m.post = self.post; m.put = self.put; m.get = self.get; m.request = self.request
        m.exceptions = types.SimpleNamespace(RequestException=Exception)
        return m


def perfil_row(email, perfis):
    return {"Chave": "1", "Campo26": "PERFIL:" + email, "Campo27": "PerfilAcesso", "Campo28": email, "Campo29": "2026-10-01 10:00:00",
            "Campo31": json.dumps({"perfis": perfis, "ativo": "S"})}


def ctx(email, nome="Usuario Teste", seg=NX_SECRET, exp=None):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": exp or int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(seg.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def fluxo_cc(amb="iagentics"):
    ch = {"iagentics": "8784", "hmg": "8545"}[amb]
    d = json.load(open(os.path.join(AQUI, "r28", amb, "maestro-%s.json" % ch), encoding="utf-8"))
    return json.loads(d["TMaestro"]["Fluxo"])


class CC:
    """executa o bloco real PARSE_PesquisaSatisfacao"""
    def __init__(self, desk, amb="iagentics"):
        self.desk = desk; self.comp = compile(R.montar_cc_bloco(fluxo_cc(amb)), "PesquisaSatisfacao", "exec")
    def __call__(self, body):
        g = {"memoria": {"BEGIN_init": copy.deepcopy(body), "PARSE_Config28": {"nx_secret": NX_SECRET, "nx_masters": ""}, "PARSE_Authorization": {"Authorization": "tok"}}}
        antigo = sys.modules.get("requests"); sys.modules["requests"] = self.desk.modulo()
        try:
            exec(self.comp, g)
        finally:
            sys.modules["requests"] = antigo
        return g["resultado"]


class Agente:
    SEG = "a" * 64
    def __init__(self, desk, prefixo="iagentics"):
        self.desk = desk; self.prefixo = prefixo; self.comp = compile(R.montar_agente(prefixo, self.SEG), "agente", "exec")
    def __call__(self, acao, params, seg=None):
        body = R.assinar(seg or self.SEG, acao, params)
        g = {"memoria": {"BEGIN_init": body, "PARSE_Authorization": {"Authorization": "tok"}}}
        antigo = sys.modules.get("requests"); sys.modules["requests"] = self.desk.modulo()
        try:
            exec(self.comp, g)
        finally:
            sys.modules["requests"] = antigo
        return g["resultado"]
