# -*- coding: utf-8 -*-
# =====================================================================
# NexoSpend NF - biblioteca comum (copiada no inicio de cada Maestro).
# Roda DENTRO de logica(memoria) no Maestro: tudo aqui e local da funcao.
# Nao usar: exec/eval/open/statistics (bloqueados no sandbox), "{{" (a
# plataforma substitui), f-strings com chaves duplas.
# =====================================================================
import json, re, time, hmac, hashlib, base64, zlib, datetime, math, unicodedata
import requests

_NXB = base64.b64decode("__NX_CFG_B64__")
NX = json.loads((zlib.decompress(_NXB) if _NXB[:1] == b"x" else _NXB).decode("utf-8"))
B = memoria.get("BEGIN_init") or {}
if not isinstance(B, dict):
    B = {}
API = "https://api.desk.ms"
T0 = time.time()


class Falha(Exception):
    pass


def agora():
    return datetime.datetime.utcnow() - datetime.timedelta(hours=3)


def agora_txt():
    return agora().strftime("%Y-%m-%d %H:%M:%S")


def hoje():
    return agora().date()


def token():
    a = memoria.get("PARSE_Authorization") or {}
    t = str((a.get("Authorization") if isinstance(a, dict) else "") or "").strip()
    if not t:
        raise Falha("Token do ambiente indisponivel. Confira se o cron CRON_nexospend_auth esta ativo.")
    return t


_CACHE = {}


def H():
    if "h" not in _CACHE:
        _CACHE["h"] = {"Authorization": token(), "Content-Type": "application/json"}
    return _CACHE["h"]


def tab(nome):
    return NX["tables"][nome]


def limpa_txt(v, n=2000):
    s = "" if v is None else str(v)
    s = s.replace("<", "(").replace(">", ")")
    return s[:n]


def z(o):
    bruto = json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "z:" + base64.urlsafe_b64encode(zlib.compress(bruto, 9)).decode("ascii")


def uz(s, padrao=None):
    s = s or ""
    try:
        if s.startswith("z:"):
            return json.loads(zlib.decompress(base64.urlsafe_b64decode(s[2:].encode("ascii"))).decode("utf-8"))
        return json.loads(s) if s else padrao
    except Exception:
        return padrao


def _dec(nome, r):
    d = {"_k": str(r.get("Chave"))}
    for lab, cn in tab(nome)["cols"].items():
        v = r.get(cn)
        d[lab] = "" if v is None else str(v)
    return d


def ler(nome, filtro=None, q=""):
    corpo = {"Pesquisa": q, "Ativo": "1"}
    cols = tab(nome)["cols"]
    if filtro:
        corpo["Filtro"] = dict((cols[k], [str(v)]) for k, v in filtro.items())
    url = API + "/TablesMaestro%d/lista" % tab(nome)["tid"]
    for t in range(3):
        try:
            r = requests.post(url, headers=H(), json=corpo, timeout=60)
            j = r.json()
            if isinstance(j, dict) and j.get("erro"):
                raise Falha(str(j.get("erro"))[:120])
            out = [_dec(nome, x) for x in (j.get("root") or [])]
            if filtro:
                out = [x for x in out if all(str(x.get(k, "")) == str(v) for k, v in filtro.items())]
            return out
        except Falha:
            raise
        except Exception as e:
            if t == 2:
                raise Falha("Nao consegui ler %s (%s)" % (tab(nome)["titulo"], str(e)[:80]))
            time.sleep(0.7 * (t + 1))


def _valor_coluna(v):
    if isinstance(v, (dict, list)):
        return z(v)
    if v is None:
        return ""
    if isinstance(v, float):
        return ("%.6f" % v).rstrip("0").rstrip(".")
    return str(v)


def gravar(nome, d, chave=""):
    cols = tab(nome)["cols"]
    row = {"Chave": str(chave or "")}
    for k, v in d.items():
        if k in cols:
            row[cols[k]] = _valor_coluna(v)
    url = API + "/TablesMaestro%d" % tab(nome)["tid"]
    try:
        r = requests.put(url, headers=H(), json={"TTableMaestro": row}, timeout=60)
    except Exception as e:
        raise Falha("Nao consegui gravar em %s (%s)" % (tab(nome)["titulo"], str(e)[:80]))
    txt = (r.text or "").strip().strip('"')
    if r.status_code != 200 or not txt.isdigit():
        raise Falha("Gravacao recusada em %s: %s" % (tab(nome)["titulo"], txt[:120]))
    return txt


def apagar(nome, chave):
    r = requests.delete(API + "/TablesMaestro%d" % tab(nome)["tid"], headers=H(), json={"Chave": str(chave)}, timeout=60)
    return r.status_code == 200


# ------------------------------------------------------------ configuracao
PADRAO_CFG = {
    "empresas": [],
    "preferencias": {"moeda": "BRL", "periodo_meses": 12, "limite_compra_pequena": 2500, "valor_minimo_oportunidade": 5000,
                     "entrega_futura": "entrega", "certeza_revisao": 80, "pais_kpi": "fornecedor", "sem_autorizacao": "alerta",
                     "custo_por_pedido": 150, "meses_minimos": 3},
    "pesos": {"valor": 35, "recorrencia": 20, "fragmentacao": 15, "preco": 15, "facilidade": 15},
    "tipos": {"contrato": {"ativo": True, "min": 3, "max": 8, "premissa": "contrato anual"},
              "formalizar": {"ativo": True, "min": 5, "max": 12, "premissa": "MSA/SOW com teto"},
              "tail": {"ativo": True, "min": 5, "max": 10, "premissa": "catalogo e cartao corporativo"},
              "consolidar": {"ativo": True, "min": 5, "max": 15, "premissa": "RFQ com 1-2 fornecedores"},
              "preco": {"ativo": True, "min": 0, "max": 0, "premissa": "calculada pelas notas"},
              "volume": {"ativo": True, "min": 3, "max": 7, "premissa": "renegociacao por volume"}},
    "limiares": {"contrato_top_pct": 20, "formalizar_notas": 3, "tail_notas": 10, "tail_fornecedores": 3, "consolidar_fornecedores": 3,
                 "consolidar_lider_pct": 60, "preco_compras": 3, "preco_variacao_pct": 15, "volume_crescimento_pct": 30,
                 "descartada_volta_pct": 50, "cadencia_variacao_pct": 60},
    "entradas": {"email": True, "erp": False, "busca_nfe": False, "busca_nfse": False, "upload": True},
    "avisos": {"rec_alta": True, "fila_revisao": True, "fila_revisao_n": 20, "problemas": True, "cancelamento": True, "resumo": "semanal"},
    "onboarding": {"passo": 0, "concluido": False, "pulados": []},
}


def cfg_todas():
    if "cfg" not in _CACHE:
        d = {}
        for r in ler("config"):
            v = uz(r.get("valor_json"), None)
            if r.get("chave"):
                d[r["chave"]] = {"_k": r["_k"], "v": v}
        _CACHE["cfg"] = d
    return _CACHE["cfg"]


def cfg(chave):
    p = PADRAO_CFG.get(chave)
    reg = cfg_todas().get(chave)
    v = reg["v"] if reg else None
    if isinstance(p, dict) and isinstance(v, dict):
        out = json.loads(json.dumps(p))
        for k, x in v.items():
            if isinstance(out.get(k), dict) and isinstance(x, dict):
                out[k].update(x)
            else:
                out[k] = x
        return out
    if v is None:
        return json.loads(json.dumps(p)) if p is not None else None
    return v


def cfg_set(chave, valor, ator="sistema"):
    reg = cfg_todas().get(chave)
    k = gravar("config", {"chave": chave, "valor_json": valor, "alterado_por": str(ator), "alterado_em": agora_txt()}, reg["_k"] if reg else "")
    cfg_todas()[chave] = {"_k": k, "v": valor}
    return k


def auditar(entidade, ref, acao, ator, detalhe=""):
    try:
        gravar("auditoria", {"entidade": entidade, "referencia": str(ref), "acao": acao, "ator": str(ator), "data_hora": agora_txt(),
                             "detalhe": limpa_txt(detalhe if isinstance(detalhe, str) else json.dumps(detalhe, ensure_ascii=False), 1500)})
    except Exception:
        pass


def avisar(destino, tipo, texto, link=""):
    try:
        gravar("avisos", {"destino": destino, "tipo": tipo, "texto": limpa_txt(texto, 400), "link": link, "data_hora": agora_txt(), "lido_por": "[]"})
    except Exception:
        pass


# ------------------------------------------------------------ acesso (ticket)
PERFIS_APP = ("gestor", "analista", "comprador", "fiscal", "admin")


def assinar(msg):
    return hmac.new(NX["segredo"].encode(), msg.encode("utf-8"), hashlib.sha256).hexdigest()


def ticket_ok(tk):
    """ticket = op|perfil_desk|expira|assinatura (emitido pela Interface ao abrir pelo Painel)."""
    p = str(tk or "").split("|")
    if len(p) != 4 or not p[2].isdigit():
        raise Falha("Acesso negado: abra o NexoSpend NF pelo menu do Painel.")
    if not hmac.compare_digest(assinar("|".join(p[:3])), p[3]):
        raise Falha("Acesso negado: ticket invalido.")
    if int(p[2]) < time.time():
        raise Falha("Sua sessao expirou. Feche e abra o NexoSpend NF de novo.")
    return p[0], p[1]


def usuarios():
    if "usu" not in _CACHE:
        _CACHE["usu"] = ler("usuarios")
    return _CACHE["usu"]


def usuario_atual():
    op, perfil_desk = ticket_ok(B.get("ticket"))
    regs = [u for u in usuarios() if u.get("operador_cod") == op and u.get("ativo") != "N"]
    u = regs[0] if regs else None
    perfis = uz(u.get("perfis"), []) if u else []
    if not isinstance(perfis, list):
        perfis = []
    if perfil_desk == "4" and "admin" not in perfis:
        perfis = perfis + ["admin"]
    if perfil_desk == "4" and not [x for x in usuarios() if x.get("ativo") != "N" and "gestor" in (uz(x.get("perfis"), []) or [])] and "gestor" not in perfis:
        perfis = perfis + ["gestor"]  # primeiro administrador: tambem gestor ate alguem ser cadastrado
    cats = uz(u.get("categorias"), []) if u else []
    return {"op": op, "perfil_desk": perfil_desk, "nome": (u or {}).get("nome") or ("Operador " + op), "perfis": perfis,
            "categorias": cats if isinstance(cats, list) else [], "_k": (u or {}).get("_k", ""),
            "avisos": uz((u or {}).get("avisos_json"), {}) or {}}


def exige(u, *perfis):
    if not any(p in u["perfis"] for p in perfis):
        raise Falha("Seu perfil nao permite esta acao.")


def so_comprador(u):
    """Comprador puro (sem perfil de visao total) ve so as categorias dele."""
    return "comprador" in u["perfis"] and not any(p in u["perfis"] for p in ("gestor", "analista", "fiscal", "admin"))


# ------------------------------------------------------------ utilidades
def num(v, padrao=0.0):
    if v is None or v == "":
        return padrao
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("R$", "").replace("US$", "").replace(" ", "")
    if re.match(r"^-?\d{1,3}(\.\d{3})*,\d+$", s) or re.match(r"^-?\d+,\d+$", s):
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except Exception:
        return padrao


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "")) if not unicodedata.combining(c))


def norm_item(s):
    s = sem_acento(s).lower()
    s = re.sub(r"(\d+)[,.](\d+)", r"\1.\2", s)
    s = re.sub(r"(\d)\s+(mm|cm|m|ml|l|kg|g|mg|un|pc|pct|cx|mt|micras|mic|gb|tb|w|v|pol)\b", r"\1\2", s)
    s = re.sub(r"\b[a-z]*\d[a-z0-9\-/]{5,}\b", " ", s)  # codigos longos
    s = re.sub(r"[^a-z0-9.%]+", " ", s)
    return " ".join(w for w in s.split() if w not in ("de", "da", "do", "para", "com", "e", "c", "p")).strip()


def so_doc(s):
    return re.sub(r"[^0-9A-Za-z]", "", str(s or "")).upper()


def cnpj_ok(c):
    c = so_doc(c)
    if len(c) != 14 or not re.match(r"^[0-9A-Z]{12}\d{2}$", c) or len(set(c)) == 1:
        return False
    v = [ord(x) - 48 for x in c]
    for n in (12, 13):
        pesos = list(range(n - 7, 1, -1)) + list(range(9, 1, -1))
        s = sum(a * b for a, b in zip(v[:n], pesos))
        d = 0 if s % 11 < 2 else 11 - s % 11
        if v[n] != d:
            return False
    return True


def cpf_ok(c):
    c = re.sub(r"\D", "", str(c or ""))
    if len(c) != 11 or len(set(c)) == 1:
        return False
    for n in (9, 10):
        s = sum(int(c[i]) * (n + 1 - i) for i in range(n))
        d = (s * 10) % 11 % 10
        if int(c[n]) != d:
            return False
    return True


def chave_ok(ch):
    ch = re.sub(r"\D", "", str(ch or ""))
    if len(ch) != 44:
        return False
    pesos = [2, 3, 4, 5, 6, 7, 8, 9]
    s = sum(int(d) * pesos[i % 8] for i, d in enumerate(reversed(ch[:43])))
    dv = 11 - s % 11
    return (0 if dv >= 10 else dv) == int(ch[43])


def mascara_doc(doc, tipo=""):
    d = so_doc(doc)
    if tipo == "CPF" or (len(d) == 11 and d.isdigit()):
        return "***.%s.%s-**" % (d[3:6], d[6:9]) if len(d) == 11 else "***"
    if len(d) == 14:
        return "%s.%s.%s/%s-%s" % (d[:2], d[2:5], d[5:8], d[8:12], d[12:])
    return d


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


SIMBOLO = {"BRL": "R$", "USD": "US$", "EUR": "\u20ac", "GBP": "\u00a3", "JPY": "\u00a5", "CHF": "CHF", "CAD": "C$", "ARS": "AR$", "CNY": "CN\u00a5", "MXN": "MX$"}


def dinheiro(v, moeda="BRL", casas=0):
    return "%s %s" % (SIMBOLO.get(moeda, moeda), br(v, casas))


def data_iso(s):
    s = str(s or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return "%s-%s-%s" % m.groups()
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", s)
    if m:
        return "%s-%s-%s" % (m.group(3), m.group(2), m.group(1))
    return ""


def data_br(s):
    s = data_iso(s)
    return "%s/%s/%s" % (s[8:10], s[5:7], s[:4]) if s else ""


def dt(s):
    s = data_iso(s)
    return datetime.date(int(s[:4]), int(s[5:7]), int(s[8:10])) if s else None


def mediana(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return 0
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def desvio(xs):
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / float(len(xs))
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


# ------------------------------------------------------------ cambio (PTAX)
def ptax(moeda, data):
    """PTAX de venda do dia util ANTERIOR a data. Retorna (taxa, data_cotacao). BRL = 1."""
    moeda = str(moeda or "BRL").upper()
    if moeda == "BRL":
        return 1.0, data_iso(data)
    d0 = dt(data) or hoje()
    chave = moeda + "|" + d0.isoformat()
    cache = _CACHE.setdefault("ptax", {})
    if chave in cache:
        return cache[chave]
    if "ptax_tab" not in _CACHE:
        _CACHE["ptax_tab"] = dict((r["moeda"] + "|" + r["data_ref"], r) for r in ler("cambio"))
    r = _CACHE["ptax_tab"].get(chave)
    if r and num(r.get("taxa_venda")) > 0:
        cache[chave] = (num(r["taxa_venda"]), r.get("data_cotacao"))
        return cache[chave]
    ini = (d0 - datetime.timedelta(days=12)).strftime("%m-%d-%Y")
    fim = (d0 - datetime.timedelta(days=1)).strftime("%m-%d-%Y")
    u = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
         "?@moeda='%s'&@dataInicial='%s'&@dataFinalCotacao='%s'&$format=json&$select=cotacaoVenda,dataHoraCotacao,tipoBoletim") % (moeda, ini, fim)
    try:
        v = requests.get(u, timeout=20).json().get("value") or []
    except Exception:
        v = []
    fech = [x for x in v if x.get("tipoBoletim") == "Fechamento"] or v
    if not fech:
        raise Falha("Sem cotacao PTAX de %s para %s." % (moeda, data_br(d0.isoformat())))
    ult = fech[-1]
    res = (float(ult["cotacaoVenda"]), str(ult["dataHoraCotacao"])[:10])
    cache[chave] = res
    try:
        gravar("cambio", {"moeda": moeda, "data_ref": d0.isoformat(), "taxa_venda": res[0], "data_cotacao": res[1]})
    except Exception:
        pass
    return res


def ptax_atual(moeda):
    return ptax(moeda, (hoje() + datetime.timedelta(days=1)).isoformat())


def conversor(moeda, datas):
    """Devolve f(data) = quantos BRL vale 1 unidade da moeda (PTAX venda do dia util anterior). Uma consulta por periodo."""
    moeda = str(moeda or "BRL").upper()
    if moeda == "BRL":
        return lambda d: 1.0
    ds = sorted(x for x in (dt(d) for d in datas) if x)
    if not ds:
        t = ptax_atual(moeda)[0]
        return lambda d: t
    ck = "serie|" + moeda
    serie = _CACHE.get(ck)
    if serie is None:
        reg = [r for r in ler("cambio", {"moeda": moeda}) if r.get("data_ref") == "serie"]
        serie = uz(reg[0].get("taxa_venda"), {}) if reg else {}
        _CACHE[ck] = serie
        _CACHE[ck + "|k"] = reg[0]["_k"] if reg else ""
    ini = ds[0] - datetime.timedelta(days=12)
    fim = min(ds[-1], hoje())
    falta = not serie or min(serie) > ini.isoformat() or max(serie) < (fim - datetime.timedelta(days=4)).isoformat()
    if falta:
        u = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
             "?@moeda='%s'&@dataInicial='%s'&@dataFinalCotacao='%s'&$format=json&$select=cotacaoVenda,dataHoraCotacao,tipoBoletim") % (
            moeda, ini.strftime("%m-%d-%Y"), fim.strftime("%m-%d-%Y"))
        try:
            v = requests.get(u, timeout=25).json().get("value") or []
        except Exception:
            v = []
        for x in v:
            if x.get("tipoBoletim") == "Fechamento":
                serie[str(x["dataHoraCotacao"])[:10]] = float(x["cotacaoVenda"])
        if not serie:
            raise Falha("Sem cotacao PTAX de %s no periodo." % moeda)
        try:
            k = gravar("cambio", {"moeda": moeda, "data_ref": "serie", "taxa_venda": z(serie), "data_cotacao": agora_txt()}, _CACHE.get(ck + "|k") or "")
            _CACHE[ck + "|k"] = k
        except Exception:
            pass
    chaves = sorted(serie)

    def f(d):
        x = dt(d) or hoje()
        alvo = (x - datetime.timedelta(days=1)).isoformat()
        lo, hi = 0, len(chaves) - 1
        best = chaves[0]
        while lo <= hi:
            m = (lo + hi) // 2
            if chaves[m] <= alvo:
                best = chaves[m]
                lo = m + 1
            else:
                hi = m - 1
        return serie[best]
    return f


# ------------------------------------------------------------ linhas de gasto e cadencia
CONTA_GASTO = ("no_gasto", "revisao", "fora")


def linhas_gasto(notas, moeda_exib="BRL"):
    """Uma linha por item que conta no gasto (vg_brl != 0). Valores em BRL (v) e na moeda de exibicao (vd)."""
    conv = conversor(moeda_exib, [n.get("data_emissao") for n in notas if n.get("status") in CONTA_GASTO])
    out = []
    for n in notas:
        if n.get("status") not in CONTA_GASTO or not n.get("data_emissao"):
            continue
        dados = n.get("_dados")
        if dados is None:
            dados = uz(n.get("dados_json"), {}) or {}
            n["_dados"] = dados
        taxa = conv(n["data_emissao"])
        serv_nota = n.get("tipo") == "NFS-e"
        for i, it in enumerate(dados.get("itens") or []):
            v = num(it.get("vg_brl"))
            if not v:
                continue
            q = num(it.get("qtd"), 1.0) or 1.0
            out.append({"id": "%s:%d" % (n["_k"], i), "nk": n["_k"], "cu": n.get("chave_unica"), "num": n.get("numero"), "tipo": n.get("tipo"),
                        "data": n["data_emissao"], "d": dt(n["data_emissao"]), "forn": n.get("fornecedor_doc"), "fnome": n.get("fornecedor_nome"),
                        "pais": n.get("pais_fornecedor") or "Brasil", "cat": it.get("categoria") or "Sem categoria", "sub": it.get("subcategoria") or "Sem categoria",
                        "norm": it.get("norm") or norm_item(it.get("descricao")), "desc": it.get("descricao") or "", "qtd": q, "un": str(it.get("unidade") or "").upper(),
                        "v": v, "vd": v / taxa if taxa else v, "serv": bool(serv_nota or str(it.get("cfop") or "")[1:] == "933" or it.get("servico")),
                        "ncm": re.sub(r"\D", "", it.get("ncm") or "")[:4], "comprador": n.get("comprador_doc") or "", "nota_vd": num(n.get("valor_gasto_brl")) / taxa if taxa else 0,
                        "cert": int(num(it.get("certeza"))), "fonte": it.get("fonte") or "", "rev": bool(it.get("revisar")), "pdf": dados.get("leitura") == "pdf"})
    return out


ROT_CAD = (("Semanal", 10), ("Quinzenal", 20), ("Mensal", 45), ("Bimestral", 75), ("Trimestral", 120), ("Semestral", 240))


def cadencia(datas, var_max=60):
    """regras-de-negocio 2.5. datas: lista de date. Devolve dict com rotulo, mediana, cv, compras, proxima, recorrente."""
    ds = sorted(set(d for d in datas if d))
    out = {"rotulo": "Esporadica", "compras": len(ds), "mediana": 0, "cv": 1.0, "proxima": "", "recorrente": False}
    if len(ds) < 3:
        return out
    iv = [(b - a).days for a, b in zip(ds, ds[1:])]
    med = mediana(iv)
    media = sum(iv) / float(len(iv))
    cv = (desvio(iv) / media) if media else 1.0
    out.update({"mediana": med, "cv": round(cv, 3)})
    if cv > var_max / 100.0 or med <= 0:
        return out
    rot = "Anual"
    for nome, lim in ROT_CAD:
        if med <= lim:
            rot = nome
            break
    out["rotulo"] = rot
    out["proxima"] = (ds[-1] + datetime.timedelta(days=int(round(med)))).isoformat()
    ult12 = [d for d in ds if d >= hoje() - datetime.timedelta(days=365)]
    out["recorrente"] = len(ult12) >= 4
    return out


def frase_cadencia(c):
    m = {"Semanal": "compra toda semana", "Quinzenal": "compra a cada 15 dias", "Mensal": "compra todo mes", "Bimestral": "compra a cada 2 meses",
         "Trimestral": "compra a cada trimestre", "Semestral": "compra a cada semestre", "Anual": "compra uma vez por ano"}
    return m.get(c.get("rotulo"), "compras esporadicas")


# ------------------------------------------------------------ categorias
def categorias():
    if "cats" not in _CACHE:
        _CACHE["cats"] = [c for c in ler("categorias") if c.get("ativa") != "N"]
    return _CACHE["cats"]


def natureza_sub(cat, sub):
    for c in categorias():
        if c["categoria"] == cat and c["subcategoria"] == sub:
            return c.get("natureza") or ""
    return ""


def resposta_ok(**k):
    k["ok"] = "S"
    k.setdefault("erro", "")
    k["ms"] = int((time.time() - T0) * 1000)
    return k
