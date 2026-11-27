# -*- coding: utf-8 -*-
"""Sandbox OFFLINE do NexoSpend NF: roda o MESMO codigo montado que vai para o Maestro (deploy.montar_python),
com as Tables em memoria e respostas simuladas para OCR, BrasilAPI, PTAX e IA. Nada vai para o Desk.

IA: modo "mock" (padrao) = agentes simulados e deterministicos, com erros PLANEJADOS por documento para provar que as camadas
de validacao pegam o erro; modo "real" = as chamadas de IA vao para a IA do Desk (precisa do .env e de rede).
Uso: from sandbox import Sandbox; sb = Sandbox(ia="mock"); sb.chamar("recebimento", {"acao": "enviar", ...})"""
import os, sys, json, re, base64, zlib, time, types, threading, datetime, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import requests as _requests_real
import deploy
from dm import RAIZ, ESTADO, carregar


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "")) if not unicodedata.combining(c))


def br(v, casas=2):
    s = ("%." + str(casas) + "f") % float(v or 0)
    i, _, f = s.partition(".")
    neg = i.startswith("-")
    i = i.lstrip("-")
    g = ""
    while len(i) > 3:
        g = "." + i[-3:] + g
        i = i[:-3]
    return ("-" if neg else "") + i + g + ("," + f if casas else "")


def z(o):
    return "z:" + base64.urlsafe_b64encode(zlib.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9)).decode("ascii")


def uz(s):
    s = s or ""
    if s.startswith("z:"):
        return json.loads(zlib.decompress(base64.urlsafe_b64decode(s[2:].encode("ascii"))).decode("utf-8"))
    return json.loads(s) if s else None


class Resp:
    def __init__(self, status=200, obj=None, text=None):
        self.status_code = status
        self._obj = obj
        self.text = text if text is not None else json.dumps(obj, ensure_ascii=False)

    def json(self):
        return self._obj if self._obj is not None else json.loads(self.text)


class Sandbox:
    def __init__(self, ia="mock"):
        self.st = carregar(ESTADO)
        self.modo_ia = ia
        self.lock = threading.RLock()
        self.tabs = dict((v["tid"], {}) for v in self.st["tables"].values())
        self.seq = 1000
        self.urls = dict((k, "https://sandbox.local/maestro/" + k) for k in list(self.st["maestros"]) + ["leitura"])
        self.segredo = "segredo-sandbox-" + "0" * 16
        nx = {"tables": self.st["tables"], "segredo": self.segredo, "urls": self.urls, "email_recebimento": ""}
        self.nx_b64 = base64.b64encode(json.dumps(nx, ensure_ascii=False).encode()).decode()
        self.codigo = {}
        self.ocr_textos = {}          # base64 do "PDF" -> texto que o OCR devolve
        self.docs = []                # documentos conhecidos pelo leitor simulado: (marcador, verdade, erros por papel)
        self.ia_log = []              # (papel, segundos, ok)
        self.alucinar = False         # faz o redator simulado inventar um numero (teste da camada revisora/checagem)
        self.tok_real = None
        if ia == "real":
            from dm import Amb
            a = Amb()
            self.tok_real = a.login()
        self.fake = types.ModuleType("requests")
        self.fake.post = lambda url, **k: self._http("POST", url, **k)
        self.fake.put = lambda url, **k: self._http("PUT", url, **k)
        self.fake.get = lambda url, **k: self._http("GET", url, **k)
        self.fake.delete = lambda url, **k: self._http("DELETE", url, **k)
        self.fake.exceptions = _requests_real.exceptions

    # ------------------------------------------------------------ tables
    def tid(self, nome):
        return self.st["tables"][nome]["tid"]

    def col(self, nome, campo):
        return self.st["tables"][nome]["cols"][campo]

    def linhas(self, nome):
        """Linhas decodificadas (rotulos da estrutura) de uma Table."""
        cols = self.st["tables"][nome]["cols"]
        out = []
        for k, r in self.tabs[self.tid(nome)].items():
            d = {"_k": str(k)}
            for lab, cn in cols.items():
                d[lab] = r.get(cn, "")
            out.append(d)
        return out

    def inserir(self, nome, d):
        cols = self.st["tables"][nome]["cols"]
        row = {}
        for k, v in d.items():
            row[cols[k]] = z(v) if isinstance(v, (dict, list)) else str(v)
        with self.lock:
            self.seq += 1
            row["Chave"] = str(self.seq)
            self.tabs[self.tid(nome)][self.seq] = row
        return str(self.seq)

    # ------------------------------------------------------------ http simulado
    def _http(self, metodo, url, headers=None, json=None, timeout=None, data=None, **k):
        corpo = json
        m = re.match(r"https://api\.desk\.ms/TablesMaestro(\d+)(/lista)?$", url)
        if m:
            tid = int(m.group(1))
            with self.lock:
                tab = self.tabs.setdefault(tid, {})
                if metodo == "POST" and m.group(2):
                    filtro = (corpo or {}).get("Filtro") or {}
                    out = []
                    for kk, r in sorted(tab.items()):
                        if all(str(r.get(c, "")) in [str(x) for x in vs] for c, vs in filtro.items()):
                            out.append(dict(r))
                    return Resp(200, {"root": out})
                if metodo == "PUT":
                    row = dict((corpo or {}).get("TTableMaestro") or {})
                    ch = str(row.pop("Chave", "") or "")
                    if ch and int(ch) in tab:
                        tab[int(ch)].update(row)
                    else:
                        self.seq += 1
                        ch = str(self.seq)
                        row["Chave"] = ch
                        tab[self.seq] = row
                    return Resp(200, text='"%s"' % ch)
                if metodo == "DELETE":
                    tab.pop(int((corpo or {}).get("Chave") or 0), None)
                    return Resp(200, text='"ok"')
        if url.startswith("https://integrations.desk.ms/") and "ai.prompt" in url:
            return self._ia(corpo or {}, timeout)
        if url == self.urls.get("leitura"):  # Maestro "Leitura de PDF em camadas", chamado pelo Recebimento
            return Resp(200, {"resultado": self.chamar("leitura", corpo or {}, sem_ticket=True)})
        if url == self.urls.get("ocr"):
            return Resp(200, {"texto": self.ocr_textos.get((corpo or {}).get("conteudo"), "")})
        if url.startswith("https://brasilapi.com.br/"):
            return Resp(404, {"message": "sandbox: sem consulta externa"})
        if url.startswith("https://olinda.bcb.gov.br/"):
            return self._ptax(url)
        return Resp(404, {"erro": "sandbox: url desconhecida " + url[:80]})

    def _ptax(self, url):
        q = urllib.parse.unquote(url)
        ini = re.search(r"@dataInicial='(\d\d)-(\d\d)-(\d{4})'", q)
        fim = re.search(r"@dataFinalCotacao='(\d\d)-(\d\d)-(\d{4})'", q)
        d0 = datetime.date(int(ini.group(3)), int(ini.group(1)), int(ini.group(2)))
        d1 = datetime.date(int(fim.group(3)), int(fim.group(1)), int(fim.group(2)))
        moeda = re.search(r"@moeda='(\w+)'", q).group(1)
        base = {"USD": 5.40, "EUR": 5.90}.get(moeda, 5.0)
        v, d = [], d0
        while d <= d1:
            if d.weekday() < 5:
                v.append({"cotacaoVenda": round(base + 0.01 * (d.toordinal() % 7), 4), "dataHoraCotacao": d.isoformat() + " 13:09:00.000", "tipoBoletim": "Fechamento"})
            d += datetime.timedelta(days=1)
        return Resp(200, {"value": v})

    # ------------------------------------------------------------ IA
    def _ia(self, corpo, timeout):
        sis, user = str(corpo.get("system") or ""), str(corpo.get("user") or "")
        papel = (re.search(r"\[papel:([a-z_]+)\]", sis) or [None, "outro"])[1]
        t0 = time.time()
        if self.modo_ia == "real":
            try:
                r = _requests_real.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers={"Authorization": self.tok_real, "Content-Type": "application/json"},
                                        json={"system": sis, "user": user}, timeout=timeout or 90)
                txt = str((r.json() or {}).get("response") or "")
            except Exception as e:
                txt = ""
            if self.alucinar and papel == "redator_relatorio":
                txt = self._injetar_alucinacao(txt)
        else:
            txt = self._ia_mock(papel, sis, user)
        with self.lock:
            self.ia_log.append((papel, round(time.time() - t0, 1), bool(txt)))
        return Resp(200, {"response": txt})

    def _injetar_alucinacao(self, txt):
        i, j = txt.find("{"), txt.rfind("}")
        try:
            o = json.loads(txt[i:j + 1])
            o["resumo"] = str(o.get("resumo") or "") + " Com isso a economia garantida chega a R$ 987.654 no ano."
            return json.dumps(o, ensure_ascii=False)
        except Exception:
            return txt

    def registrar_doc(self, marcador, verdade, erros=None):
        self.docs.append((marcador, verdade, erros or {}))

    def _ia_mock(self, papel, sis, user):
        if papel in ("leitor_a", "leitor_b"):
            p = papel[-1]
            for marc, verdade, erros in self.docs:
                if marc in user:
                    e = erros.get(p)
                    if e == "FALHA":
                        return "nao consegui ler"
                    o = json.loads(json.dumps(verdade))
                    o.update(e or {})
                    return json.dumps(o, ensure_ascii=False)
            return "{}"
        if papel == "arbitro_pdf":
            return json.dumps(self._arbitro(user), ensure_ascii=False)
        if papel in ("classificador_a", "classificador_b"):
            return json.dumps(self._classificar(papel[-1], user), ensure_ascii=False)
        if papel == "redator_relatorio":
            return json.dumps(self._redator(user), ensure_ascii=False)
        if papel == "revisor_relatorio":
            return json.dumps(self._revisor(user), ensure_ascii=False)
        return ""  # motor/MIA: sem texto -> o codigo usa o texto-modelo calculado

    def _arbitro(self, user):
        js, texto = user.split("\nTEXTO:\n", 1)
        pedido = json.loads(js)["campos"]
        tl = sem_acento(texto).lower()
        out = {}
        for campo, cands in pedido.items():
            melhor, ms, trecho = None, 0, ""
            for v in cands:
                reps = [str(v)]
                if campo == "valor_total":
                    reps = [br(float(v))]
                elif campo == "data" and re.match(r"\d{4}-\d\d-\d\d", str(v)):
                    reps = ["%s/%s/%s" % (v[8:10], v[5:7], v[:4]), v]
                elif campo in ("emitente_doc", "comprador_doc") and len(str(v)) == 14:
                    reps = ["%s.%s.%s/%s-%s" % (v[:2], v[2:5], v[5:8], v[8:12], v[12:]), v]
                for rep in reps:
                    for m in re.finditer(re.escape(rep.lower()), tl):
                        antes = tl[max(0, m.start() - 45):m.start()]
                        s = 1
                        if campo == "data":
                            s += 2 if "emiss" in antes[-25:] else 0
                            s -= 3 if "venc" in antes[-25:] else 0
                        if campo == "valor_total":
                            s += 2 if "total" in antes else 0
                            s -= 3 if "produtos" in antes[-25:] else 0
                        if campo in ("emitente_doc",):
                            s += 2 if re.search(r"emitente|prestador", antes) else 0
                            s -= 3 if re.search(r"destinat|tomador", antes) else 0
                        if s > ms:
                            melhor, ms, trecho = v, s, texto[max(0, m.start() - 30):m.end()]
            out[campo] = {"valor": melhor, "trecho": trecho} if melhor is not None and ms >= 2 else {"valor": None, "trecho": ""}
        return {"campos": out}

    KW = {"a": [(r"ar.?condicionado", "Manutencao predial", 78), (r"kit boas.?vindas|brinde|personalizad", "Brindes", 79),
                (r"licenca|software", "Software e licencas", 84), (r"luva|epi(?![a-z])", "Materiais de limpeza e EPI", 82),
                (r"treinamento|curso|workshop", "Treinamento", 83), (r"xpto", "Insumos de producao", 45), (r"caixa", "Embalagens", 82),
                (r"mold", "Manutencao de maquinas", 76)],
          "b": [(r"ar.?condicionado", "Instalacoes", 72), (r"kit boas.?vindas|brinde|personalizad", "Brindes", 76),
                (r"licenca|software", "Software e licencas", 80), (r"luva|epi(?![a-z])", "Materiais de limpeza e EPI", 79),
                (r"treinamento|curso", "Treinamento", 81), (r"xpto", "Papelaria", 40), (r"cabo de rede|cat ?6", "Hardware", 80),
                (r"mold", "Manutencao de maquinas", 74)]}

    def _classificar(self, p, user):
        j = json.loads(user)
        tax = {}
        for l in str(j.get("taxonomia") or "").split("\n"):
            m = re.match(r"^(.+?) > (.+?): ", l)
            if m:
                tax[sem_acento(m.group(2)).lower()] = (m.group(1), m.group(2))
        out = []
        for it in j.get("itens") or []:
            d = sem_acento(it.get("descricao")).lower()
            for rx, sub, cert in self.KW[p]:
                if re.search(rx, d) and sem_acento(sub).lower() in tax:
                    c, s = tax[sem_acento(sub).lower()]
                    out.append({"i": it["i"], "categoria": c, "subcategoria": s, "certeza": cert, "alternativas": [], "motivo": "descricao '%s'" % rx.split("|")[0]})
                    break
        return {"itens": out}

    def _redator(self, user):
        f = json.loads(user)
        k = f.get("kpis") or {}
        res = "Nos %s, o gasto foi de %s em %s notas de %s fornecedores." % (f.get("periodo"), k.get("gasto_txt"), k.get("notas"), k.get("fornecedores"))
        if k.get("oportunidades"):
            res += " Ha %s de gasto enderecavel em oportunidades de sourcing, com economia estimada de %s." % (k.get("oportunidade_txt"), k.get("economia_txt"))
        if self.alucinar:
            res += " Com isso a economia garantida chega a R$ 987.654 no ano."
        dest = ["%s: %s" % (i["titulo"], i["texto"]) for i in (f.get("insights") or [])[:4]]
        pri = list(f.get("acoes_sugeridas") or [])[:4]
        return {"resumo": res, "destaques": dest, "prioridades": pri}

    def _revisor(self, user):
        j = json.loads(user)
        fatos, ras = j.get("fatos") or {}, j.get("rascunho") or {}
        ok_dig = set(re.sub(r"\D", "", m) for m in re.findall(r"\d[\d.,]*", json.dumps(fatos, ensure_ascii=False)))
        probs = []

        def limpa(t):
            frases = re.split(r"(?<=\.)\s+", str(t or ""))
            boas = []
            for fr in frases:
                ruins = [m for m in re.findall(r"\d[\d.,]*\d", fr) if re.sub(r"\D", "", m) not in ok_dig]
                if ruins:
                    probs.append("numero sem fonte nos fatos: %s" % ruins[0])
                else:
                    boas.append(fr)
            return " ".join(boas)
        ver = {"resumo": limpa(ras.get("resumo")), "destaques": [limpa(x) for x in ras.get("destaques") or []], "prioridades": [limpa(x) for x in ras.get("prioridades") or []]}
        return {"aprovado": not probs, "problemas": probs, "versao": ver}

    # ------------------------------------------------------------ execucao do Maestro
    def code(self, modulo):
        if modulo not in self.codigo:
            ac = deploy.ACOES_LEITURA + deploy.ACOES_DECISAO if modulo == "api" else None
            extra = {"__PAGINA_Z__": ""} if modulo == "interface" else None
            self.codigo[modulo] = deploy.montar_python(modulo, self.nx_b64, extra, ac).split("\n", 1)[1]
        return self.codigo[modulo]

    def ticket(self, op="4", perfil="4"):
        import hmac, hashlib
        m = "%s|%s|%d" % (op, perfil, int(time.time()) + 3600)
        return m + "|" + hmac.new(self.segredo.encode(), m.encode(), hashlib.sha256).hexdigest()

    def chamar(self, modulo, corpo, op="4", perfil="4", sem_ticket=False):
        corpo = dict(corpo)
        if not sem_ticket:
            corpo.setdefault("ticket", self.ticket(op, perfil))
        g = {"memoria": {"BEGIN_init": corpo, "PARSE_Authorization": {"Authorization": "sandbox"}}}
        antigo = sys.modules.get("requests")
        sys.modules["requests"] = self.fake
        try:
            exec(self.code(modulo), g)
        finally:
            sys.modules["requests"] = antigo
        return g["resultado"]

    # ------------------------------------------------------------ cargas iniciais
    def carregar_categorias(self):
        arv = json.load(open(os.path.join(RAIZ, "tables", "categorias_v1.json"), encoding="utf-8"))["categorias"]
        for c in arv:
            for s in c["subs"]:
                self.inserir("categorias", {"categoria": c["categoria"], "subcategoria": s["sub"], "descricao": s["desc"], "exemplos": s["ex"], "ncm_prefixos": s["ncm"],
                                            "servico_codigos": s["serv"], "cnae_prefixos": s["cnae"], "natureza": c["natureza"], "ativa": "S", "palavras": s["pal"]})

    def config(self, chave, valor):
        self.inserir("config", {"chave": chave, "valor_json": valor, "alterado_por": "sandbox", "alterado_em": "2026-10-19 00:00:00"})
