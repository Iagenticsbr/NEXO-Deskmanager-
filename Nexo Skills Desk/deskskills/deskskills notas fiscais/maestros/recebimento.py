# =====================================================================
# NexoSpend NF - Recebimento de Notas
# acoes: enviar (arquivo do upload), conferir (nota lida de PDF), erp_notas
# (registros do ERP com chave de integracao), email (mailhook do Maestro).
# Etapa 01 + 02 do produto: le, confere, decide o que e gasto, cadastra o
# fornecedor, converte moeda e classifica cada item.
# =====================================================================
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

CFOP_COMPRA_ENTRADA = ("1101", "1102", "2101", "2102", "3101", "3102", "1126", "2126", "3126", "1556", "2556", "3556", "1407", "2407")
CFOP_SERVICO = ("5933", "6933")
CFOP_INDUSTRIALIZACAO = ("5124", "5125", "6124", "6125")
CFOP_ENTREGA_FUTURA_FAT = ("5922", "6922")
CFOP_ENTREGA_FUTURA_ENT = ("5116", "5117", "6116", "6117")
CFOP_DEVOLUCAO = ("5201", "5202", "5208", "5209", "5210", "5410", "5411", "5412", "5413", "5503", "5553", "5555", "5556", "5660", "5661",
                  "5662", "5918", "5919", "6201", "6202", "6208", "6209", "6210", "6410", "6411", "6412", "6413", "6503", "6553", "6555",
                  "6556", "6660", "6661", "6662", "6918", "6919", "1201", "1202", "2201", "2202", "1410", "1411", "2410", "2411")


def _ln(tag):
    return str(tag).rsplit("}", 1)[-1]


def filho(el, nome):
    if el is None:
        return None
    for c in list(el):
        if _ln(c.tag) == nome:
            return c
    return None


def filhos(el, nome):
    return [] if el is None else [c for c in list(el) if _ln(c.tag) == nome]


def primeiro(*els):
    for e in els:
        if e is not None:
            return e
    return None


def desc(el, nome):
    if el is None:
        return None
    for c in el.iter():
        if _ln(c.tag) == nome:
            return c
    return None


def tx(el, caminho, padrao=""):
    """caminho 'a/b/c': 1o passo procurado em qualquer nivel, os demais como filhos."""
    if el is None:
        return padrao
    partes = caminho.split("/")
    cur = desc(el, partes[0])
    for p in partes[1:]:
        cur = filho(cur, p)
    if cur is None or cur.text is None:
        return padrao
    return cur.text.strip()


def _xml(bruto):
    if isinstance(bruto, str):
        bruto = bruto.encode("utf-8")
    i = bruto.find(b"<")
    if i < 0:
        raise ValueError("sem xml")
    return ET.fromstring(bruto[i:])


def nota_vazia(tipo):
    return {"tipo": tipo, "numero": "", "serie": "", "chave": "", "data": "", "natureza": "", "moeda": "BRL", "situacao": "autorizada",
            "emit": {"doc": "", "nome": "", "fantasia": "", "cidade": "", "uf": "", "pais": "Brasil"},
            "dest": {"doc": "", "nome": "", "pais": "Brasil"}, "totais": {}, "itens": [], "pagamento": [], "refs": [], "alertas": [],
            "leitura": "xml", "tp_nf": "1"}


def _pais(cod, nome):
    nome = str(nome or "").strip()
    if nome:
        return nome.title() if nome.isupper() else nome
    return "Brasil" if str(cod or "1058") == "1058" else "Exterior"


def ler_nfe(root):
    n = nota_vazia("NF-e")
    inf = desc(root, "infNFe")
    n["chave"] = re.sub(r"\D", "", inf.get("Id", "")) if inf is not None else ""
    ide = desc(inf, "ide")
    n["numero"] = tx(ide, "nNF")
    n["serie"] = tx(ide, "serie")
    n["data"] = (tx(ide, "dhEmi") or tx(ide, "dEmi"))[:10]
    n["natureza"] = tx(ide, "natOp")
    n["tp_nf"] = tx(ide, "tpNF", "1")
    if tx(ide, "mod") == "65":
        n["tipo"] = "NFC-e"
    em = filho(inf, "emit")
    n["emit"] = {"doc": so_doc(tx(em, "CNPJ") or tx(em, "CPF")), "nome": tx(em, "xNome"), "fantasia": tx(em, "xFant"),
                 "cidade": tx(em, "enderEmit/xMun"), "uf": tx(em, "enderEmit/UF"), "pais": _pais(tx(em, "enderEmit/cPais"), tx(em, "enderEmit/xPais"))}
    de = filho(inf, "dest")
    n["dest"] = {"doc": so_doc(tx(de, "CNPJ") or tx(de, "CPF") or tx(de, "idEstrangeiro")), "nome": tx(de, "xNome"),
                 "pais": _pais(tx(de, "enderDest/cPais"), tx(de, "enderDest/xPais")), "estrangeiro": "S" if desc(de, "idEstrangeiro") is not None else "N"}
    for d in filhos(inf, "det"):
        p = filho(d, "prod")
        imp = filho(d, "imposto")
        it = {"codigo": tx(p, "cProd"), "descricao": tx(p, "xProd"), "ncm": tx(p, "NCM"), "cfop": tx(p, "CFOP"), "unidade": tx(p, "uCom"),
              "qtd": num(tx(p, "qCom")), "vun": num(tx(p, "vUnCom")), "vprod": num(tx(p, "vProd")), "desconto": num(tx(p, "vDesc")),
              "frete": num(tx(p, "vFrete")), "seguro": num(tx(p, "vSeg")), "outros": num(tx(p, "vOutro")),
              "ipi": num(tx(imp, "vIPI")) if imp is not None else 0.0, "st": num(tx(imp, "vICMSST")) if imp is not None else 0.0,
              "ii": num(tx(imp, "vII")) if imp is not None else 0.0}
        it["valor"] = round(it["vprod"] - it["desconto"] + it["frete"] + it["seguro"] + it["outros"] + it["ipi"] + it["st"] + it["ii"], 2)
        n["itens"].append(it)
    tot = desc(inf, "ICMSTot")
    for k, tag in (("produtos", "vProd"), ("frete", "vFrete"), ("seguro", "vSeg"), ("desconto", "vDesc"), ("ipi", "vIPI"), ("icms", "vICMS"),
                   ("st", "vST"), ("outros", "vOutro"), ("total", "vNF")):
        n["totais"][k] = num(tx(tot, tag))
    tt = desc(inf, "total")
    for k in ("vIBS", "vCBS", "vIBSCBS", "vIS"):
        e = desc(tt, k)
        if e is not None and e.text:
            n["totais"][k[1:].lower()] = num(e.text)
    for dp in filhos(desc(inf, "pag"), "detPag") if desc(inf, "pag") is not None else []:
        n["pagamento"].append({"forma": tx(dp, "tPag"), "valor": num(tx(dp, "vPag"))})
    for r in (inf.iter() if inf is not None else []):
        if _ln(r.tag) == "refNFe" and r.text:
            n["refs"].append(r.text.strip())
    prot = desc(root, "infProt")
    cst = tx(prot, "cStat") if prot is not None else ""
    if cst in ("101", "151", "135", "155"):
        n["situacao"] = "cancelada"
    elif cst in ("110", "301", "302", "303"):
        n["situacao"] = "denegada"
    elif cst in ("100", "150"):
        n["situacao"] = "autorizada"
    else:
        n["situacao"] = "sem_confirmacao"
    return n


def _serv_cod(s):
    s = str(s or "").strip()
    if re.match(r"^\d{1,2}\.\d{1,2}", s):
        a, b = s.split(".")[:2]
        return "%02d%02d" % (int(re.sub(r"\D", "", a) or 0), int(re.sub(r"\D", "", b)[:2] or 0))
    d = re.sub(r"\D", "", s)
    return d[:4] if len(d) >= 4 else d.zfill(4)


def ler_nfse_nacional(root):
    n = nota_vazia("NFS-e")
    inf = desc(root, "infNFSe")
    n["chave"] = re.sub(r"\D", "", inf.get("Id", "")) if inf is not None else ""
    n["numero"] = tx(inf, "nNFSe")
    dps = desc(root, "infDPS")
    n["serie"] = tx(dps, "serie")
    n["data"] = (tx(dps, "dhEmi") or tx(dps, "dCompet") or tx(inf, "dhProc"))[:10]
    em = primeiro(filho(inf, "emit"), desc(dps, "prest"))
    n["emit"] = {"doc": so_doc(tx(em, "CNPJ") or tx(em, "CPF")), "nome": tx(em, "xNome"), "fantasia": tx(em, "xFant"),
                 "cidade": tx(inf, "xLocEmi"), "uf": tx(em, "enderNac/UF") or tx(em, "UF"), "pais": "Brasil"}
    to = desc(dps, "toma")
    n["dest"] = {"doc": so_doc(tx(to, "CNPJ") or tx(to, "CPF") or tx(to, "NIF")), "nome": tx(to, "xNome"), "pais": "Brasil"}
    serv = desc(dps, "serv")
    v = num(tx(dps, "vServPrest/vServ") or tx(dps, "vServ"))
    n["itens"].append({"codigo": tx(serv, "cTribNac"), "descricao": tx(serv, "xDescServ") or "Servico", "ncm": "", "cfop": "",
                       "servico": _serv_cod(tx(serv, "cTribNac")), "nbs": tx(serv, "cNBS"), "unidade": "SV", "qtd": 1.0, "vun": v, "vprod": v,
                       "desconto": 0.0, "valor": v})
    n["totais"] = {"servicos": v, "total": v, "liquido": num(tx(inf, "vLiq")), "iss": num(tx(inf, "vISSQN"))}
    for k in ("vIBS", "vCBS"):
        e = desc(root, k)
        if e is not None and e.text:
            n["totais"][k[1:].lower()] = num(e.text)
    st = tx(inf, "cStat")
    n["situacao"] = "cancelada" if st in ("101", "102") else "autorizada"
    return n


def ler_nfse_abrasf(root):
    n = nota_vazia("NFS-e")
    inf = primeiro(desc(root, "InfNfse"), root)
    n["numero"] = tx(inf, "Numero")
    n["data"] = (tx(inf, "DataEmissao") or tx(root, "DataEmissao"))[:10]
    pr = primeiro(desc(root, "PrestadorServico"), desc(root, "Prestador"))
    n["emit"] = {"doc": so_doc(tx(pr, "Cnpj") or tx(pr, "Cpf")), "nome": tx(pr, "RazaoSocial") or tx(root, "RazaoSocial"),
                 "fantasia": tx(pr, "NomeFantasia"), "cidade": "", "uf": tx(pr, "Uf"), "pais": "Brasil"}
    to = primeiro(desc(root, "TomadorServico"), desc(root, "Tomador"))
    n["dest"] = {"doc": so_doc(tx(to, "Cnpj") or tx(to, "Cpf")), "nome": tx(to, "RazaoSocial"), "pais": "Brasil"}
    v = num(tx(root, "ValorServicos"))
    n["itens"].append({"codigo": tx(root, "CodigoTributacaoMunicipio"), "descricao": (tx(root, "Discriminacao") or "Servico")[:300], "ncm": "",
                       "cfop": "", "servico": _serv_cod(tx(root, "ItemListaServico")), "unidade": "SV", "qtd": 1.0, "vun": v, "vprod": v,
                       "desconto": 0.0, "valor": v})
    n["totais"] = {"servicos": v, "total": v, "liquido": num(tx(root, "ValorLiquidoNfse")), "iss": num(tx(root, "ValorIss"))}
    if desc(root, "NfseCancelamento") is not None or desc(root, "Cancelamento") is not None:
        n["situacao"] = "cancelada"
    return n


def ler_registro(r):
    """Registro vindo de planilha (invoice/ERP) ou da conferencia de um PDF."""
    tipo = str(r.get("tipo") or "Invoice").strip() or "Invoice"
    n = nota_vazia(tipo)
    n["leitura"] = "registro"
    n["numero"] = str(r.get("numero") or "").strip()
    n["serie"] = str(r.get("serie") or "").strip()
    n["chave"] = re.sub(r"\D", "", str(r.get("chave") or ""))
    n["data"] = data_iso(r.get("data"))
    n["moeda"] = (str(r.get("moeda") or "BRL").strip().upper() or "BRL")[:3]
    n["natureza"] = str(r.get("natureza") or "")
    pais = str(r.get("pais") or ("Brasil" if n["moeda"] == "BRL" else "")).strip()
    n["emit"] = {"doc": so_doc(r.get("fornecedor_doc")), "nome": str(r.get("fornecedor_nome") or "").strip(), "fantasia": "", "cidade": "",
                 "uf": "", "pais": pais or "Exterior"}
    n["dest"] = {"doc": so_doc(r.get("comprador_doc")), "nome": str(r.get("comprador_nome") or ""), "pais": "Brasil"}
    sit = str(r.get("situacao") or "autorizada").lower()
    n["situacao"] = "cancelada" if sit.startswith("cancel") else "autorizada"
    for i in r.get("itens") or []:
        q = num(i.get("quantidade"), 1.0) or 1.0
        vt = num(i.get("valor_total"))
        vu = num(i.get("valor_unitario")) or (vt / q if q else vt)
        if not vt:
            vt = round(vu * q, 2)
        n["itens"].append({"codigo": str(i.get("codigo") or ""), "descricao": str(i.get("descricao") or "").strip(), "ncm": re.sub(r"\D", "", str(i.get("ncm") or "")),
                           "cfop": re.sub(r"\D", "", str(i.get("cfop") or "")), "servico": _serv_cod(i.get("servico")) if i.get("servico") else "",
                           "unidade": str(i.get("unidade") or "UN"), "qtd": q, "vun": vu, "vprod": vt, "desconto": 0.0, "valor": vt})
    tot = num(r.get("valor_total")) or round(sum(i["valor"] for i in n["itens"]), 2)
    n["totais"] = {"total": tot, "produtos": round(sum(i["vprod"] for i in n["itens"]), 2)}
    return n


def ler_evento(root):
    tp = tx(root, "tpEvento")
    ch = re.sub(r"\D", "", tx(root, "chNFe") or tx(root, "chNFSe"))
    cst = tx(primeiro(desc(root, "retEvento"), desc(root, "infEvento"), root), "cStat")
    if tp in ("110111", "110112") or desc(root, "e101101") is not None:
        if cst and cst not in ("135", "136", "155", "100"):
            return {"evento": "ignorado", "chave": ch, "motivo": "evento nao homologado (cStat %s)" % cst}
        return {"evento": "cancelamento", "chave": ch, "data": tx(root, "dhEvento")[:10]}
    return {"evento": "outro", "chave": ch, "tipo": tp}


def ler_xml(bruto):
    try:
        root = _xml(bruto)
    except Exception:
        return None, "ilegivel"
    nomes = set(_ln(e.tag) for e in root.iter())
    raiz = _ln(root.tag)
    if raiz in ("procEventoNFe", "evento", "envEvento", "procEventoNFSe", "pedRegEvento") or ("infEvento" in nomes and "infNFe" not in nomes):
        return ler_evento(root), "evento"
    if "infNFe" in nomes:
        return ler_nfe(root), "nota"
    if "infNFSe" in nomes:
        return ler_nfse_nacional(root), "nota"
    if "InfNfse" in nomes or "CompNfse" in nomes or "Nfse" in nomes:
        return ler_nfse_abrasf(root), "nota"
    return None, "nao_e_nota"


# ------------------------------------------------------------ PDF / imagem
def ocr(formato, b64):
    ts = str(int(time.time()))
    sig = assinar("ocr|" + ts + "|" + hashlib.sha256(b64.encode("ascii")).hexdigest()[:32])
    r = requests.post(NX["urls"]["ocr"], json={"tipo": "pdf" if formato == "pdf" else "image", "conteudo": b64, "ts": ts, "sig": sig}, timeout=120)
    j = r.json()
    j = j.get("resultado", j) if isinstance(j, dict) else {}
    return str(j.get("texto") or "")


def ia(system, user, timeout=60):
    try:
        r = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H(), json={"system": system, "user": user}, timeout=timeout)
        txt = str((r.json() or {}).get("response") or "")
        ini, fim = txt.find("{"), txt.rfind("}")
        return json.loads(txt[ini:fim + 1]) if ini > -1 and fim > ini else None
    except Exception:
        return None


# ---- Leitura de PDF em camadas ------------------------------------------------
# 1) regras do documento (chave de acesso com DV, CNPJ/CPF com DV, rotulos de total/data/numero)
# 2) dois leitores de IA independentes (extrator e auditor), em paralelo
# 3) consenso campo a campo (a chave de acesso vale como prova; 2 fontes iguais + valor presente no texto)
# 4) arbitro de IA so para os campos que ficaram em duvida (a resposta precisa existir no texto)
# 5) checagens cruzadas: itens x total (frete/desconto/impostos rateados), chave x emitente/numero/mes
# So os campos criticos que continuarem em duvida vao para a conferencia da pessoa.
RE_DIN = r"\d{1,3}(?:[.,]\d{3})*[.,]\d{2}(?!\d)"
OCR_TROCA = str.maketrans("OIl", "011")
CAMPOS_PDF = ("tipo", "chave", "numero", "serie", "data", "emitente_doc", "emitente_nome", "comprador_doc", "moeda", "valor_total")
CRITICOS = ("chave", "emitente_doc", "valor_total", "data", "numero", "itens")
PESO_FONTE = {"chave": 2, "regras": 1, "a": 1, "b": 1, "soma_itens": 1}
NOME_CAMPO = {"chave": "chave de acesso", "emitente_doc": "CNPJ/CPF do emitente", "valor_total": "valor total", "data": "data de emissao",
              "numero": "numero da nota", "itens": "itens da nota", "serie": "serie", "emitente_nome": "nome do emitente", "comprador_doc": "CNPJ comprador",
              "moeda": "moeda", "tipo": "tipo de documento"}
NOME_FONTE = {"chave": "chave de acesso", "regras": "regras", "a": "leitor A", "b": "leitor B", "soma_itens": "soma dos itens", "arbitro": "arbitro"}
PEDIDO_LEITURA = {"tipo": "NF-e|NFS-e|Invoice", "chave_acesso": "44 digitos ou null", "numero": "", "serie": "", "data_emissao": "AAAA-MM-DD",
                  "emitente_doc": "CNPJ/CPF de quem vende ou presta", "emitente_nome": "", "destinatario_doc": "CNPJ/CPF de quem compra (tomador)",
                  "destinatario_nome": "", "moeda": "BRL|USD|EUR", "pais_emitente": "", "valor_total": 0, "valor_produtos": 0, "frete": 0, "seguro": 0,
                  "desconto": 0, "outras_despesas": 0, "ipi": 0, "icms_st": 0,
                  "itens": [{"descricao": "", "codigo": "", "ncm": "", "cfop": "", "servico": "codigo LC 116 (ex.: 17.01) se for servico", "quantidade": 0, "unidade": "",
                             "valor_unitario": 0, "valor_total": 0}]}
ROT_TOTAL = (r"valor total da nota", r"v\. ?total da nota", r"total da nota", r"valor total da nfs-?e", r"valor total do servico", r"valor total dos servicos",
             r"valor dos servicos", r"valor liquido da nota", r"total due", r"amount due", r"invoice total", r"grand total",
             r"valor total(?! dos produtos| do icms| do ipi| dos tributos| aprox| de tributos| dos impostos)", r"(?<![a-z])total(?! dos produtos| do icms| aprox)")
ROT_ACESS = {"produtos": r"valor total dos produtos", "frete": r"valor do frete", "seguro": r"valor do seguro", "desconto": r"(?<![a-z])desconto",
             "outros": r"outras despesas(?: acessorias)?", "ipi": r"valor (?:total )?do ipi", "st": r"valor do icms (?:subst\w*|st)"}


def valor_txt(s):
    s = str(s or "").strip().replace(" ", "")
    if re.match(r"^-?\d{1,3}(\.\d{3})*,\d{1,4}$", s) or re.match(r"^-?\d+,\d{1,4}$", s):
        return float(s.replace(".", "").replace(",", "."))
    if re.match(r"^-?\d{1,3}(,\d{3})*\.\d{1,4}$", s) or re.match(r"^-?\d+(\.\d+)?$", s):
        return float(s.replace(",", ""))
    return None


def valor_campo(v):
    if v is None or v == "" or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return valor_txt(re.sub(r"[^\d.,\-]", "", str(v)))


def contexto_pdf(t):
    vals = set()
    for m in re.findall(RE_DIN, t):
        v = valor_txt(m)
        if v is not None:
            vals.add(round(v, 2))
    datas = set()
    for d, m_, a in re.findall(r"(?<!\d)(\d{2})/(\d{2})/(\d{4})(?!\d)", t):
        datas.add("%s-%s-%s" % (a, m_, d))
    for a, m_, d in re.findall(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)", t):
        datas.add("%s-%s-%s" % (a, m_, d))
    alnum = so_doc(t)
    return {"t": t, "tl": sem_acento(t).lower(), "valores": vals, "datas": datas, "alnum": alnum, "alnum_ocr": alnum.translate(OCR_TROCA), "numeros": re.sub(r"(?<=\d)\.(?=\d)", "", t),
            "palavras": set(norm_item(t).split())}


def no_texto(campo, v, ctx):
    """O valor escolhido precisa estar escrito no documento (evita valor calculado ou inventado pelo leitor)."""
    if v in (None, ""):
        return False
    if campo == "valor_total":
        return round(float(v), 2) in ctx["valores"]
    if campo in ("emitente_doc", "comprador_doc", "chave"):
        return so_doc(v) in ctx["alnum"] or so_doc(v) in ctx["alnum_ocr"]
    if campo == "data":
        return v in ctx["datas"]
    if campo in ("numero", "serie"):
        d = re.sub(r"\D", "", str(v))
        if not d or not re.match(r"^[\d.\s]+$", str(v)):
            return so_doc(v) in ctx["alnum"]
        return bool(re.search(r"(?<!\d)0*" + d.lstrip("0") + r"(?!\d)", ctx["numeros"]))
    if campo == "emitente_nome":
        w = [x for x in norm_item(v).split() if len(x) > 2][:3]
        return bool(w) and all(x in ctx["palavras"] for x in w)
    return True


def valido_pdf(campo, v, emps):
    if v in (None, ""):
        return False
    if campo == "chave":
        return chave_ok(v)
    if campo == "emitente_doc":
        d = so_doc(v)
        return (cnpj_ok(d) or cpf_ok(d)) and not (emps and eh_do_cliente(d, emps))
    if campo == "comprador_doc":
        d = so_doc(v)
        return cnpj_ok(d) or cpf_ok(d)
    if campo == "data":
        x = dt(v)
        return bool(x) and x.year >= 2000 and x <= hoje() + datetime.timedelta(days=1)
    if campo == "valor_total":
        return float(v) > 0
    if campo == "moeda":
        return v in SIMBOLO
    if campo == "tipo":
        return v in ("NF-e", "NFS-e", "NFC-e", "Invoice")
    return len(str(v).strip()) >= 1


def mesmo_pdf(campo, a, b):
    if campo == "valor_total":
        return abs(float(a) - float(b)) < 0.011
    if campo == "emitente_nome":
        x, y = set(norm_item(a).split()), set(norm_item(b).split())
        return bool(x and y) and len(x & y) / float(len(x | y)) >= 0.5
    if campo in ("numero", "serie"):
        return (re.sub(r"\D", "", str(a)).lstrip("0") or str(a).upper()) == (re.sub(r"\D", "", str(b)).lstrip("0") or str(b).upper())
    return str(a).strip().upper() == str(b).strip().upper()


def norm_numero(v):
    v = str(v or "").strip()
    if not v or v.lower() in ("null", "none"):
        return None
    return (re.sub(r"\D", "", v).lstrip("0") or "0") if re.match(r"^[\d.\s]+$", v) else v.upper()


def extrair_regras(t, ctx, emps):
    """Camada 1: o que da para provar so com o texto (sem IA)."""
    tl = ctx["tl"]
    r = {"acess": {}}
    junto = re.sub(r"(?<=\d)[ .]+(?=\d)", "", t)
    trechos = [re.sub(r"[ .]", "", x).translate(OCR_TROCA) for x in re.findall(r"[\dOIl][\dOIl .]{42,}[\dOIl]", t)]
    chaves = []
    for run in re.findall(r"\d{44,}", junto + " " + " ".join(trechos)):
        for i in range(0, len(run) - 43):
            c = run[i:i + 44]
            if c not in chaves and chave_ok(c) and c[20:22] in ("55", "65") and 11 <= int(c[:2]) <= 53 and 1 <= int(c[4:6]) <= 12:
                chaves.append(c)
    validos, suspeitos = [], []
    up = t.upper()
    for p in (r"(?<![0-9A-Z])[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}(?![0-9A-Z])", r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)",
              r"(?<![\d/.])\d{14}(?![\d/])"):
        for m in re.finditer(p, up):
            d = so_doc(m.group(0))
            ok = cnpj_ok(d) if len(d) == 14 else cpf_ok(d)
            (validos if ok else suspeitos).append((m.start(), d))
    validos = list(dict.fromkeys(d for _, d in sorted(validos)))
    suspeitos = [d for d in dict.fromkeys(d for _, d in sorted(suspeitos)) if d not in validos]
    if chaves:
        ch = chaves[0]
        r.update({"chave": ch, "chave_emit": ch[6:20], "chave_numero": str(int(ch[25:34])), "chave_serie": str(int(ch[22:25])), "chave_aamm": ch[2:6]})
    emit = [d for d in validos if not (emps and eh_do_cliente(d, emps))]
    comp = [d for d in validos if emps and eh_do_cliente(d, emps)]
    r["emitente_doc"] = emit[0] if emit else None
    r["comprador_doc"] = comp[0] if comp else None
    m = (re.search(r"emissao[^\d\n]{0,60}(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", tl)
         or re.search(r"(?:invoice date|date of issue|issue date)[^\d\n]{0,30}(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})", tl))
    r["data"] = data_iso(m.group(1)) if m else None
    r["numero"] = None
    for p in (r"(?:nf-?e|nfs-?e|nota fiscal|danfe)[^\n\d]{0,30}?n(?:o|umero)\.?\s*[:\-]?\s*(\d[\d.]{0,14})",
              r"numero (?:da nota|da nfs-?e|do documento|da nf-?e)\s*[:\-]?\s*(\d[\d.]{0,14})",
              r"(?<![a-z])no\.?\s*[:\-]?\s*(\d{1,3}(?:\.\d{3})+|\d{1,9})(?![\d,])",
              r"(?:^|\n)\s*numero\s*[:\-]?\s*(\d[\d.]{0,14})",
              r"invoice\s*(?:no\.?|number|#)\s*[:\-]?\s*([a-z0-9][a-z0-9\-/]{1,20})"):
        m = re.search(p, tl)
        if m:
            r["numero"] = norm_numero(m.group(1))
            break
    m = re.search(r"serie\s*[:\-]?\s*(\d{1,3})(?!\d)", tl)
    r["serie"] = (m.group(1).lstrip("0") or "0") if m else None
    r["valor_total"] = None
    for rot in ROT_TOTAL:
        m = re.search("(?:" + rot + r")[^\d\n]{0,45}(?:\n[^\d\n]{0,45})?(" + RE_DIN + ")", tl)
        if m:
            r["valor_total"] = valor_txt(m.group(1))
            break
    for k, rot in ROT_ACESS.items():
        m = re.search("(?:" + rot + r")[^\d\n]{0,30}(" + RE_DIN + ")", tl)
        r["acess"][k] = valor_txt(m.group(1)) if m else 0.0
    r["moeda"] = "USD" if re.search(r"us\$|(?<![a-z])usd(?![a-z])", tl) else ("EUR" if re.search(r"\u20ac|(?<![a-z])eur(?![a-z])", tl) else ("BRL" if "r$" in tl else None))
    if r.get("chave"):
        r["tipo"] = "NFC-e" if r["chave"][20:22] == "65" else "NF-e"
    elif re.search(r"nfs-?e|nota fiscal de servico|prestador de servico", tl):
        r["tipo"] = "NFS-e"
    elif re.search(r"invoice", tl):
        r["tipo"] = "Invoice"
    elif re.search(r"danfe|nf-e", tl):
        r["tipo"] = "NF-e"
    else:
        r["tipo"] = None
    return r, validos, suspeitos


def normalizar_leitura(j):
    def s(k):
        v = j.get(k)
        return "" if v is None or str(v).strip().lower() in ("null", "none") else str(v).strip()
    tp = s("tipo")
    serie = re.sub(r"\D", "", s("serie"))
    out = {"tipo": {"nfe": "NF-e", "nf-e": "NF-e", "nfse": "NFS-e", "nfs-e": "NFS-e", "invoice": "Invoice", "nfc-e": "NFC-e"}.get(tp.lower().replace(" ", ""), tp or None),
           "chave": re.sub(r"\D", "", s("chave_acesso")) or None, "numero": norm_numero(s("numero")), "serie": (serie.lstrip("0") or "0") if serie else None,
           "data": data_iso(s("data_emissao")) or None, "emitente_doc": so_doc(s("emitente_doc")) or None, "emitente_nome": s("emitente_nome") or None,
           "comprador_doc": so_doc(s("destinatario_doc")) or None, "comprador_nome": s("destinatario_nome"), "moeda": s("moeda").upper()[:3] or None,
           "pais": s("pais_emitente"), "valor_total": valor_campo(j.get("valor_total")),
           "acess": dict((k, valor_campo(j.get(c)) or 0.0) for k, c in (("produtos", "valor_produtos"), ("frete", "frete"), ("seguro", "seguro"), ("desconto", "desconto"),
                                                                        ("outros", "outras_despesas"), ("ipi", "ipi"), ("st", "icms_st")))}
    itens = []
    for i in j.get("itens") or []:
        if not isinstance(i, dict):
            continue
        d = str(i.get("descricao") or "").strip()
        q = valor_campo(i.get("quantidade")) or 1.0
        vu = valor_campo(i.get("valor_unitario"))
        vt = valor_campo(i.get("valor_total"))
        if vt is None and vu is not None:
            vt = round(vu * q, 2)
        if not d or not vt:
            continue
        itens.append({"descricao": d[:300], "codigo": str(i.get("codigo") or "")[:60], "ncm": re.sub(r"\D", "", str(i.get("ncm") or ""))[:8],
                      "cfop": re.sub(r"\D", "", str(i.get("cfop") or ""))[:4], "servico": str(i.get("servico") or "") if re.match(r"^\s*\d{1,2}\.?\d{2}", str(i.get("servico") or "")) else "",
                      "quantidade": q, "unidade": str(i.get("unidade") or "UN")[:6],
                      "valor_unitario": vu if vu is not None else round(vt / q, 6), "valor_total": round(vt, 2)})
    out["itens"] = itens
    return out


def leitor_pdf(t, papel):
    """Camada 2: dois leitores independentes (prompts diferentes) leem o mesmo texto."""
    if papel == "a":
        sis = ("[papel:leitor_a] Voce extrai dados de notas fiscais brasileiras (DANFE de NF-e, NFS-e) e invoices a partir de texto de OCR. "
               "Responda somente JSON valido. Nunca invente valores: use null quando nao encontrar.")
    else:
        sis = ("[papel:leitor_b] Voce e um auditor fiscal conferindo, linha a linha, a leitura de um documento (DANFE, NFS-e ou invoice) vindo de OCR. "
               "Leia o cabecalho, o quadro de totais e a tabela de itens. Copie os valores exatamente como aparecem: nao arredonde e nao calcule o que nao esta escrito. "
               "Emitente e quem vende ou presta o servico; destinatario/tomador e quem compra. Data de emissao nao e data de vencimento nem de saida. "
               "Responda somente JSON valido; use null quando nao encontrar.")
    j = ia(sis, "Formato da resposta (JSON): " + json.dumps(PEDIDO_LEITURA, ensure_ascii=False) + "\nTEXTO DO DOCUMENTO:\n" + t[:14000], timeout=90)
    return normalizar_leitura(j) if isinstance(j, dict) else None


def votar(campo, fontes, ctx, emps):
    """Camada 3: consenso de um campo. fontes = [(fonte, valor)]."""
    grupos, rejeitadas = [], []
    for f, v in fontes:
        if valido_pdf(campo, v, emps):
            for g in grupos:
                if mesmo_pdf(campo, g["valor"], v):
                    g["fontes"].append(f)
                    break
            else:
                grupos.append({"valor": v, "fontes": [f]})
        else:
            rejeitadas.append((f, v))
    for g in grupos:
        g["peso"] = sum(PESO_FONTE.get(f, 1) for f in g["fontes"])
        g["no_texto"] = no_texto(campo, g["valor"], ctx)
    grupos.sort(key=lambda g: (-g["peso"], not g["no_texto"]))
    det = {"valor": None, "status": "ausente", "fontes": dict((f, v) for f, v in fontes), "nota": "nao encontrado no documento",
           "candidatos": [g["valor"] for g in grupos] + [v for f, v in rejeitadas if v not in [g["valor"] for g in grupos]]}
    if not grupos:
        if rejeitadas:
            det.update({"status": "duvida", "nota": "valor lido nao passou na validacao (%s)" % ", ".join("%s: %s" % (NOME_FONTE.get(f, f), v) for f, v in rejeitadas)})
        return det
    g = grupos[0]
    det["valor"] = g["valor"]
    empate = len(grupos) > 1 and grupos[1]["peso"] == g["peso"]
    forte = "chave" in g["fontes"] or (g["peso"] >= 2 and g["no_texto"])
    lidos = " e ".join(NOME_FONTE.get(f, f) for f in g["fontes"])
    divergentes = ["%s leu %s" % ("/".join(NOME_FONTE.get(f, f) for f in x["fontes"]), x["valor"]) for x in grupos[1:]] + \
                  ["%s leu %s (invalido)" % (NOME_FONTE.get(f, f), v) for f, v in rejeitadas]
    if forte and not empate:
        if divergentes:
            det.update({"status": "corrigido", "nota": "confirmado por %s; descartado: %s" % (lidos, "; ".join(divergentes))})
        else:
            det.update({"status": "confirmado", "nota": "confirmado por " + lidos})
    elif len(grupos) == 1 and g["no_texto"] and campo not in CRITICOS:
        det.update({"status": "confirmado", "nota": "lido por " + lidos})
    else:
        motivo = "fontes divergentes: " + "; ".join(["%s leu %s" % (lidos, g["valor"])] + divergentes) if divergentes else (
            "so uma fonte leu (%s)" % lidos if g["peso"] < 2 else "valor nao aparece escrito no texto")
        det.update({"status": "duvida", "nota": motivo})
    return det


def arbitrar(t, pedido):
    """Camada 4: arbitro de IA para os campos em duvida. Devolve {campo: {valor, trecho}}."""
    if not pedido:
        return {}
    sis = ("[papel:arbitro_pdf] Voce e o arbitro de uma leitura de documento fiscal feita por dois leitores que discordaram. Para cada campo, decida qual candidato "
           "esta correto lendo o TEXTO; se nenhum estiver certo e o valor correto estiver escrito no texto, informe-o. Considere o rotulo ao lado do valor "
           "(data de emissao x vencimento; valor total da nota x valor dos produtos; CNPJ do emitente x do destinatario). Copie o trecho exato do texto que prova a decisao. "
           "Responda somente JSON no formato {\"campos\": {\"nome_do_campo\": {\"valor\": \"\", \"trecho\": \"\"}}}; use null quando o texto nao permitir decidir.")
    j = ia(sis, json.dumps({"campos": pedido}, ensure_ascii=False) + "\nTEXTO:\n" + t[:14000], timeout=60)
    c = (j or {}).get("campos") if isinstance(j, dict) else None
    return c if isinstance(c, dict) else {}


def norm_campo(campo, v):
    if v in (None, "") or str(v).strip().lower() in ("null", "none"):
        return None
    if campo == "valor_total":
        return valor_campo(v)
    if campo in ("emitente_doc", "comprador_doc"):
        return so_doc(v) or None
    if campo == "chave":
        return re.sub(r"\D", "", str(v)) or None
    if campo == "data":
        return data_iso(v) or None
    if campo in ("numero", "serie"):
        return norm_numero(v)
    return str(v).strip()


def reconciliar(itens, total, acess):
    """Itens x total. Frete/seguro/outras/IPI/ST/desconto e arredondamento sao rateados nos itens, como no XML. Devolve (itens, nota) ou (None, motivo)."""
    if not itens or not total:
        return None, "sem itens"
    soma = round(sum(num(i.get("valor_total")) for i in itens), 2)
    tol = max(0.05, total * 0.001)
    extra = round(sum(num(acess.get(k)) for k in ("frete", "seguro", "outros", "ipi", "st")) - num(acess.get("desconto")), 2)
    if abs(soma - total) <= tol:
        nota = "itens somam o total"
    elif extra and abs(soma + extra - total) <= tol:
        nota = "itens + frete/impostos - desconto (%s) somam o total; valor rateado nos itens" % br(extra)
    elif abs(soma - total) <= max(1.0, total * 0.005):
        nota = "diferenca de arredondamento (%s) rateada nos itens" % br(total - soma)
    else:
        return None, "itens somam %s e o total e %s" % (br(soma), br(total))
    dif = round(total - soma, 2)
    out = [dict(i) for i in itens]
    acum = 0.0
    for k, i in enumerate(out):
        i["vprod"] = num(i.get("valor_total"))
        if dif and soma:
            parte = round(dif * i["vprod"] / soma, 2) if k < len(out) - 1 else round(dif - acum, 2)
            acum += parte
            i["valor_total"] = round(i["vprod"] + parte, 2)
            i["ajuste"] = parte
    return out, nota


def aplicar_itens_pdf(n, itens):
    """Depois do ler_registro: guarda o valor do produto (vprod) e o rateio de cada item."""
    for it, src in zip(n["itens"], itens):
        if "vprod" in src:
            it["vprod"] = round(num(src["vprod"]), 2)
            it["ajuste"] = num(src.get("ajuste"))
    n["totais"]["produtos"] = round(sum(i["vprod"] for i in n["itens"]), 2)


def ler_pdf_texto(texto, emps=None):
    """Le a nota a partir do texto do OCR, em camadas. Devolve (nota, confiavel, motivos)."""
    t = texto or ""
    ctx = contexto_pdf(t)
    if not re.search(r"nota fiscal|danfe|nfs-?e|invoice|fatura|factura|documento auxiliar", ctx["tl"]):
        return None, False, ["nao parece nota fiscal"]
    emps = empresas_cliente() if emps is None else emps
    rg, docs_ok, docs_susp = extrair_regras(t, ctx, emps)
    with ThreadPoolExecutor(max_workers=2) as ex:
        fa, fb = ex.submit(leitor_pdf, t, "a"), ex.submit(leitor_pdf, t, "b")
        la, lb = fa.result(), fb.result()
    if not la and not lb:
        return None, False, ["leitura automatica indisponivel"]
    camadas = [{"nome": "Regras do documento", "ok": True, "det": "%s; %d CNPJ/CPF valido(s)%s" % (
                    "chave de acesso valida" if rg.get("chave") else "sem chave de acesso legivel", len(docs_ok),
                    ("; %d documento(s) com digito invalido (provavel erro de OCR)" % len(docs_susp)) if docs_susp else "")},
               {"nome": "Leitor IA A (extrator)", "ok": bool(la), "det": ("%d item(ns) lido(s)" % len(la["itens"])) if la else "sem resposta"},
               {"nome": "Leitor IA B (auditor)", "ok": bool(lb), "det": ("%d item(ns) lido(s)" % len(lb["itens"])) if lb else "sem resposta"}]
    somas = []
    for l in (la, lb):
        if l and l["itens"]:
            ac = l["acess"]
            somas.append(round(sum(i["valor_total"] for i in l["itens"]) + sum(ac[k] for k in ("frete", "seguro", "outros", "ipi", "st")) - ac["desconto"], 2))
    soma_itens = somas[0] if len(somas) == 2 and abs(somas[0] - somas[1]) < 0.011 else None
    campos = {}
    for c in CAMPOS_PDF:
        f = []
        if c == "chave" and rg.get("chave"):
            f.append(("chave", rg["chave"]))
        if c in ("emitente_doc", "numero", "serie") and rg.get("chave"):
            f.append(("chave", rg["chave_" + {"emitente_doc": "emit", "numero": "numero", "serie": "serie"}[c]]))
        if c != "chave" and rg.get(c) not in (None, ""):
            f.append(("regras", rg[c]))
        for nome, l in (("a", la), ("b", lb)):
            if l and l.get(c) not in (None, ""):
                f.append((nome, l[c]))
        if c == "valor_total" and soma_itens:
            f.append(("soma_itens", soma_itens))
        campos[c] = votar(c, f, ctx, emps)
    # checagem cruzada da data com o mes da chave
    ch = campos["chave"]["valor"]
    if ch and campos["data"]["valor"] and campos["data"]["status"] != "duvida" and campos["data"]["valor"][2:4] + campos["data"]["valor"][5:7] != ch[2:6]:
        campos["data"].update({"status": "duvida", "nota": "mes da data (%s) nao confere com a chave de acesso (%s/%s)" % (data_br(campos["data"]["valor"]), ch[4:6], ch[2:4])})
    tipo = campos["tipo"]["valor"] or ("NF-e" if ch else None)
    moeda = campos["moeda"]["valor"] or "BRL"

    def critico(c):
        if c == "chave":
            return tipo in ("NF-e", "NFC-e")
        if c == "emitente_doc":
            return moeda == "BRL" and tipo != "Invoice"
        return c in CRITICOS
    duv = [c for c in CAMPOS_PDF if campos[c]["status"] in ("duvida", "ausente") and (critico(c) or campos[c]["status"] == "duvida")]
    arb_n = 0
    if duv:
        resp = arbitrar(t, dict((c, campos[c]["candidatos"]) for c in duv))
        for c in duv:
            x = resp.get(c) if isinstance(resp.get(c), dict) else {}
            v = norm_campo(c, x.get("valor"))
            if v is not None and valido_pdf(c, v, emps) and no_texto(c, v, ctx):
                if c == "data" and ch and v[2:4] + v[5:7] != ch[2:6]:
                    continue
                campos[c].update({"valor": v, "status": "arbitrado", "nota": "decidido pelo arbitro: \"%s\"" % limpa_txt(x.get("trecho") or v, 90)})
                arb_n += 1
        camadas.append({"nome": "Arbitro IA", "ok": True, "det": "%d de %d campo(s) em duvida decidido(s) com prova no texto" % (arb_n, len(duv))})
    else:
        camadas.append({"nome": "Arbitro IA", "ok": True, "det": "nao foi preciso: leitores e regras concordaram"})
    # itens x total
    total = campos["valor_total"]["valor"] if campos["valor_total"]["status"] not in ("duvida", "ausente") else None
    escolha = None
    for nome, l in (("a", la), ("b", lb)):
        if not l or not l["itens"] or not total:
            continue
        for ac in [l["acess"]] + [x["acess"] for x in (la, lb) if x and x is not l] + [rg["acess"]]:
            its, nota = reconciliar(l["itens"], total, ac)
            if its:
                escolha = escolha or (nome, its, nota, ac)
                break
    leitores_itens = [l for l in (la, lb) if l and l["itens"]]
    if escolha:
        nome, its, nota, acess = escolha
        outro = lb if nome == "a" else la
        bate = bool(outro and outro["itens"] and len(outro["itens"]) == len(its) and abs(sum(i["valor_total"] for i in outro["itens"]) - sum(i["vprod"] for i in its)) < 0.05)
        st_it = "confirmado" if bate or not outro or not outro["itens"] else "corrigido"
        campos["itens"] = {"valor": "%d item(ns)" % len(its), "status": st_it, "nota": "%s (lista do %s%s)" % (nota, NOME_FONTE[nome], ", igual a do outro leitor" if bate else ""),
                           "fontes": dict((k, "%d item(ns)" % len(l["itens"])) for k, l in (("a", la), ("b", lb)) if l)}
    else:
        base = leitores_itens[0] if leitores_itens else {"itens": [], "acess": rg["acess"]}
        nome = "a" if base is la else "b"
        its, acess = [dict(i) for i in base["itens"]], base["acess"]
        motivo = reconciliar(base["itens"], total, acess)[1] if total else "aguardando o valor total"
        campos["itens"] = {"valor": "%d item(ns)" % len(its), "status": "duvida" if total or not its else "aguardando", "nota": motivo,
                           "fontes": dict((k, "%d item(ns)" % len(l["itens"])) for k, l in (("a", la), ("b", lb)) if l)}
    ruins = [i["descricao"][:40] for i in its if i.get("valor_unitario") and abs(num(i["quantidade"]) * num(i["valor_unitario"]) - num(i.get("vprod", i["valor_total"]))) > max(0.05, 0.01 * num(i.get("vprod", i["valor_total"])))]
    chk = []
    if ch:
        chk.append({"nome": "Chave de acesso com digito verificador valido", "ok": True})
        chk.append({"nome": "CNPJ do emitente confere com a chave", "ok": so_doc(campos["emitente_doc"]["valor"]) == ch[6:20]})
        chk.append({"nome": "Numero e serie conferem com a chave", "ok": mesmo_pdf("numero", campos["numero"]["valor"] or "x", str(int(ch[25:34])))})
        chk.append({"nome": "Mes de emissao confere com a chave", "ok": bool(campos["data"]["valor"]) and campos["data"]["valor"][2:4] + campos["data"]["valor"][5:7] == ch[2:6]})
    chk.append({"nome": "Itens somam o valor total", "ok": campos["itens"]["status"] in ("confirmado", "corrigido"), "det": campos["itens"]["nota"]})
    chk.append({"nome": "Quantidade x valor unitario confere em todos os itens", "ok": not ruins, "det": ", ".join(ruins[:3])})
    if docs_susp:
        chk.append({"nome": "Documentos com digito invalido no texto (provavel erro de OCR)", "ok": False, "det": ", ".join(docs_susp[:3])})
    if emps:
        chk.append({"nome": "Comprador e um CNPJ cadastrado da empresa", "ok": bool(campos["comprador_doc"]["valor"]) and eh_do_cliente(campos["comprador_doc"]["valor"], emps)})
    camadas.append({"nome": "Checagens cruzadas", "ok": all(x["ok"] for x in chk), "det": "%d de %d ok" % (sum(1 for x in chk if x["ok"]), len(chk))})
    crit = [c for c in CRITICOS if (critico(c) or c == "itens") and campos.get(c, {}).get("status") in ("duvida", "ausente")]
    avisos = [c for c in CAMPOS_PDF if c not in crit and campos[c]["status"] == "duvida"]
    corr = [c for c in list(CAMPOS_PDF) + ["itens"] if campos.get(c, {}).get("status") == "corrigido"]
    arbs = [c for c in CAMPOS_PDF if campos[c]["status"] == "arbitrado"]
    conf = max(5, min(100, 100 - 20 * len(crit) - 6 * len(corr) - 4 * len(arbs) - 3 * len(avisos) - (5 if docs_susp else 0)))
    V = lambda c: campos[c]["valor"] if campos[c]["status"] not in ("duvida", "ausente") else None
    base_l = la or lb
    reg = {"tipo": tipo or "PDF", "numero": V("numero") or campos["numero"]["valor"] or "", "serie": V("serie") or "", "data": V("data") or campos["data"]["valor"] or "",
           "chave": V("chave") or "",
           "fornecedor_doc": V("emitente_doc") or campos["emitente_doc"]["valor"] or (campos["emitente_doc"].get("candidatos") or [""])[0] or "", "fornecedor_nome": campos["emitente_nome"]["valor"] or base_l.get("emitente_nome") or "",
           "comprador_doc": V("comprador_doc") or "", "comprador_nome": base_l.get("comprador_nome") or "", "moeda": moeda, "pais": base_l.get("pais") or "",
           "valor_total": V("valor_total") or campos["valor_total"]["valor"] or 0, "itens": its}
    n = ler_registro(reg)
    aplicar_itens_pdf(n, its)
    n["leitura"] = "pdf"
    if n["tipo"] not in ("NF-e", "NFS-e", "Invoice", "NFC-e"):
        n["tipo"] = "PDF"
    for c in campos:
        if campos[c]["status"] not in ("duvida", "ausente"):
            campos[c].pop("candidatos", None)
    n["leitura_pdf"] = {"campos": campos, "camadas": camadas, "checagens": chk, "duvidas": crit, "avisos": avisos, "confianca": conf, "acess": acess,
                        "itens_fonte": nome, "quando": agora_txt()}
    motivos = ["%s: %s" % (NOME_CAMPO.get(c, c), campos[c]["nota"]) for c in crit]
    notas_alerta = ["Leitura corrigida (%s): %s" % (NOME_CAMPO.get(c, c), campos[c]["nota"]) for c in corr if c != "itens"] + \
                   ["Decidido pelo arbitro (%s): %s" % (NOME_CAMPO.get(c, c), campos[c]["nota"]) for c in arbs] + \
                   ["Conferir depois (%s): %s" % (NOME_CAMPO.get(c, c), campos[c]["nota"]) for c in avisos]
    n["notas_leitura"] = [limpa_txt(x, 240) for x in notas_alerta]
    return n, not crit, motivos


def ler_pdf(texto):
    """A leitura em camadas roda no Maestro 'Leitura de PDF em camadas' (mesmo codigo, outra entrada): o fluxo do Recebimento
    com ela passaria do limite de tamanho da plataforma. Pedido assinado com o segredo do app, janela de 10 minutos."""
    ts = str(int(time.time()))
    sig = assinar("leitura|" + ts + "|" + hashlib.sha256(texto.encode("utf-8")).hexdigest()[:32])
    try:
        r = requests.post(NX["urls"]["leitura"], json={"texto": texto, "ts": ts, "sig": sig}, timeout=280)
        j = r.json()
        j = j.get("resultado", j) if isinstance(j, dict) and isinstance(j.get("resultado"), dict) else j
    except Exception as e:
        j = {"ok": "N", "erro": str(e)[:80]}
    if not isinstance(j, dict) or j.get("ok") != "S":
        return None, False, ["leitura automatica indisponivel (%s)" % limpa_txt((j or {}).get("erro") if isinstance(j, dict) else "", 80)]
    return j.get("nota"), bool(j.get("confiavel")), j.get("motivos") or []


def principal_leitura():
    """Entrada do Maestro 'Leitura de PDF em camadas' (o deploy troca principal por esta funcao)."""
    texto = str(B.get("texto") or "")
    ts = str(B.get("ts") or "0")
    esp = assinar("leitura|" + ts + "|" + hashlib.sha256(texto.encode("utf-8")).hexdigest()[:32])
    if not (ts.isdigit() and abs(time.time() - int(ts)) < 600 and hmac.compare_digest(esp, str(B.get("sig") or ""))):
        raise Falha("Acesso negado.")
    n, confiavel, motivos = ler_pdf_texto(texto)
    return resposta_ok(nota=n, confiavel=confiavel, motivos=motivos)


def registro_conferido(ex, dados, campos_pessoa, itens_novos, ator):
    """Conferencia so do que ficou em duvida: aplica o que a pessoa corrigiu sobre a leitura em camadas."""
    lp = dados.get("leitura_pdf") or {}
    cs = lp.get("campos") or {}

    def val(c):
        v = campos_pessoa.get(c)
        if v is not None and str(v).strip() != "":
            return norm_campo(c, v)
        return (cs.get(c) or {}).get("valor")
    emit, dest = dados.get("emit") or {}, dados.get("dest") or {}
    total = valor_campo(val("valor_total")) or num((dados.get("totais") or {}).get("total"))
    if isinstance(itens_novos, list) and itens_novos:
        base = [{"descricao": str(i.get("descricao") or "").strip(), "ncm": i.get("ncm") or "", "cfop": i.get("cfop") or "", "unidade": i.get("unidade") or "UN",
                 "quantidade": valor_campo(i.get("quantidade")) or 1.0, "valor_unitario": valor_campo(i.get("valor_unitario")),
                 "valor_total": valor_campo(i.get("valor_total")) or round((valor_campo(i.get("valor_unitario")) or 0) * (valor_campo(i.get("quantidade")) or 1.0), 2)}
                for i in itens_novos if isinstance(i, dict) and str(i.get("descricao") or "").strip()]
    else:
        base = [{"descricao": i.get("descricao"), "codigo": i.get("codigo"), "ncm": i.get("ncm"), "cfop": i.get("cfop"), "unidade": i.get("unidade"), "servico": i.get("servico"),
                 "quantidade": i.get("qtd"), "valor_unitario": i.get("vun"), "valor_total": num(i.get("vprod", i.get("valor")))} for i in dados.get("itens") or []]
    rec, nota = reconciliar([b for b in base if b["valor_total"]], total, lp.get("acess") or {})
    its = rec or base
    reg = {"tipo": val("tipo") or ex.get("tipo"), "numero": val("numero") or ex.get("numero"), "serie": val("serie") or ex.get("serie"), "data": data_iso(val("data")) or ex.get("data_emissao"),
           "chave": val("chave") or "", "fornecedor_doc": val("emitente_doc") or emit.get("doc"), "fornecedor_nome": val("emitente_nome") or emit.get("nome"),
           "comprador_doc": val("comprador_doc") or dest.get("doc"), "comprador_nome": dest.get("nome"), "moeda": val("moeda") or ex.get("moeda") or "BRL",
           "pais": emit.get("pais"), "valor_total": total, "itens": its}
    for c, v in campos_pessoa.items():
        if c in CAMPOS_PDF and str(v).strip() != "":
            cs.setdefault(c, {}).update({"valor": norm_campo(c, v), "status": "pessoa", "nota": "conferido por " + str(ator)})
    for c in lp.get("duvidas") or []:
        if c in cs and cs[c].get("status") in ("duvida", "ausente") and c != "itens":
            cs[c].update({"status": "pessoa", "nota": "mantido na conferencia por " + str(ator)})
    if "itens" in cs:
        cs["itens"].update({"status": "pessoa" if itens_novos else ("confirmado" if rec else "duvida"),
                            "nota": ("itens corrigidos por %s; " % ator if itens_novos else "") + (nota or "")})
    lp.update({"campos": cs, "duvidas": [], "conferida_por": str(ator), "conferida_em": agora_txt()})
    return reg, its, lp


# ------------------------------------------------------------ conferencias e gasto
def empresas_cliente():
    return [so_doc(e.get("cnpj")) for e in cfg("empresas") if so_doc(e.get("cnpj"))]


def eh_do_cliente(doc, emps):
    d = so_doc(doc)
    return bool(d) and any(d == e or (len(d) == 14 and len(e) == 14 and d[:8] == e[:8]) for e in emps)


def decidir_gasto(n, pref):
    """Marca cada item com vg (valor que conta no gasto, na moeda da nota) e motivo quando fica fora."""
    ef = pref.get("entrega_futura") or "entrega"
    for it in n["itens"]:
        c = str(it.get("cfop") or "")
        it["gasto"], it["motivo_fora"] = True, ""
        if n["situacao"] in ("cancelada", "denegada"):
            it["gasto"], it["motivo_fora"] = False, "Cancelada"
        elif not c or n["tipo"] in ("NFS-e", "Invoice"):
            pass
        elif c in CFOP_DEVOLUCAO:
            it["gasto"], it["motivo_fora"] = False, "Devolucao"
        elif c in CFOP_ENTREGA_FUTURA_FAT:
            if ef != "faturamento":
                it["gasto"], it["motivo_fora"] = False, "Adiantamento"
        elif c in CFOP_ENTREGA_FUTURA_ENT:
            if ef == "faturamento":
                it["gasto"], it["motivo_fora"] = False, "Entrega futura ja contada no faturamento"
        elif c in CFOP_SERVICO or c in CFOP_INDUSTRIALIZACAO or c[1:] == "933":
            pass
        elif c[1:3] == "15":
            it["gasto"], it["motivo_fora"] = False, "Transferencia entre filiais"
        elif c[1] == "9":
            it["gasto"], it["motivo_fora"] = False, "Remessa"
        elif c[0] == "7":
            it["gasto"], it["motivo_fora"] = False, "Exportacao"
        it["vg"] = it["valor"] if it["gasto"] else 0.0


def conferir(n, emps, pref):
    """Conferencias de regras-de-negocio 1.3. Devolve (problema, alertas)."""
    al = []
    if n["tipo"] in ("NF-e", "NFC-e") and n.get("leitura") == "xml" and not chave_ok(n["chave"]):
        return "Chave de acesso invalida", al
    if n["tipo"] == "NF-e" and n.get("leitura") != "xml" and n["chave"] and not chave_ok(n["chave"]):
        return "Chave de acesso invalida", al
    d = n["forn"]["doc"]
    if n["forn"].get("tipo_doc") == "CNPJ" and not cnpj_ok(d):
        al.append("CNPJ do fornecedor com digito invalido")
    if n["forn"].get("tipo_doc") == "CPF" and not cpf_ok(d):
        al.append("CPF do fornecedor com digito invalido")
    if not emps:
        al.append("Cadastre os CNPJs compradores em Configuracoes para conferir o destinatario")
    elif not n.get("comprador_doc"):
        al.append("Comprador nao identificado no documento")
    elif not eh_do_cliente(n["comprador_doc"], emps):
        return "Nota de outro CNPJ", al
    tot = n["totais"].get("total") or 0
    sp = round(sum(i.get("vprod", i["valor"]) for i in n["itens"]), 2)
    tp = n["totais"].get("produtos") or n["totais"].get("servicos") or 0
    sv = round(sum(i["valor"] for i in n["itens"]), 2)
    if (tp and abs(sp - tp) > 0.05) or (tot and abs(sv - tot) > max(0.05, tot * 0.002)):
        al.append("Total nao confere com os itens")
    if n["situacao"] == "sem_confirmacao":
        al.append("Autorizacao nao confirmada")
        if pref.get("sem_autorizacao") == "bloquear":
            return "Autorizacao nao confirmada", al
    if n["data"] and dt(n["data"]) and dt(n["data"]) > hoje():
        al.append("Data de emissao no futuro")
    if not n["data"]:
        return "Data de emissao nao identificada", al
    if not n["itens"]:
        return "Nota sem itens", al
    return "", al


def definir_partes(n, emps):
    """Fornecedor = emitente; numa nota de entrada emitida pelo proprio cliente, a outra parte."""
    e, d = n["emit"], n["dest"]
    cliente_emitiu = n["tipo"] in ("NF-e", "NFC-e") and (n.get("tp_nf") == "0" or (emps and eh_do_cliente(e["doc"], emps) and not eh_do_cliente(d["doc"], emps)))
    if cliente_emitiu:
        f = {"doc": d["doc"], "nome": d["nome"], "fantasia": "", "cidade": "", "uf": "", "pais": d.get("pais") or "Exterior"}
        n["comprador_doc"] = e["doc"]
        n["emitida_pelo_cliente"] = True
    else:
        f = dict(e)
        n["comprador_doc"] = d["doc"]
        n["emitida_pelo_cliente"] = False
    doc = so_doc(f["doc"])
    if len(doc) == 14 and (doc.isdigit() or cnpj_ok(doc)):
        f["tipo_doc"] = "CNPJ"
    elif len(doc) == 11 and doc.isdigit():
        f["tipo_doc"] = "CPF"
    else:
        f["tipo_doc"] = "EXT"
        if not doc:
            doc = "EXT-" + re.sub(r"[^A-Z0-9]", "", sem_acento(f["nome"]).upper())[:24] + "-" + re.sub(r"[^A-Z]", "", sem_acento(f.get("pais") or "").upper())[:3]
    f["doc"] = doc
    if f["tipo_doc"] != "EXT" and (not f.get("pais") or f.get("pais") == "Exterior"):
        f["pais"] = "Brasil"
    n["forn"] = f


def chave_unica(n):
    if n["tipo"] in ("NF-e", "NFC-e") and n["chave"] and len(n["chave"]) == 44:
        return n["chave"]
    if n["tipo"] == "NFS-e" and n["chave"] and len(n["chave"]) >= 40:
        return "NFSE" + n["chave"]
    if n["chave"] and len(n["chave"]) == 44 and chave_ok(n["chave"]):
        return n["chave"]
    base = "%s|%s|%s|%.2f" % (n["forn"]["doc"], re.sub(r"\D", "", n["numero"]) or n["numero"], n["data"], n["totais"].get("total") or 0)
    return "H" + hashlib.sha1(base.encode("utf-8")).hexdigest()[:24]


# ------------------------------------------------------------ fornecedor
def fornecedor_upsert(f, enriquecer=True):
    ex = ler("fornecedores", {"documento": f["doc"]})
    if ex:
        r = ex[0]
        if not r.get("razao_social") and f.get("nome"):
            gravar("fornecedores", {"razao_social": limpa_txt(f["nome"], 200)}, r["_k"])
        return r
    d = {"documento": f["doc"], "tipo_doc": f["tipo_doc"], "razao_social": limpa_txt(f.get("nome"), 200), "nome_fantasia": limpa_txt(f.get("fantasia"), 120),
         "cidade": limpa_txt(f.get("cidade"), 80), "uf": f.get("uf") or "", "pais": f.get("pais") or "Brasil", "tem_contrato": "N", "estrategico": "N"}
    if enriquecer and f["tipo_doc"] == "CNPJ" and f["doc"].isdigit():
        try:
            r = requests.get("https://brasilapi.com.br/api/cnpj/v1/" + f["doc"], timeout=12)
            if r.status_code == 200:
                j = r.json()
                d.update({"razao_social": limpa_txt(j.get("razao_social") or d["razao_social"], 200),
                          "nome_fantasia": limpa_txt(j.get("nome_fantasia") or d["nome_fantasia"], 120),
                          "cidade": limpa_txt((j.get("municipio") or d["cidade"] or "").title(), 80), "uf": j.get("uf") or d["uf"],
                          "atividade": limpa_txt(j.get("cnae_fiscal_descricao"), 200), "cnae": str(j.get("cnae_fiscal") or ""),
                          "porte": limpa_txt(j.get("porte") or j.get("descricao_porte"), 60),
                          "situacao_cadastral": limpa_txt(j.get("descricao_situacao_cadastral"), 40), "enriquecido_em": agora_txt()})
        except Exception:
            pass
    d["_k"] = gravar("fornecedores", d)
    return d


# ------------------------------------------------------------ classificacao
def regras_ativas():
    if "regras" not in _CACHE:
        _CACHE["regras"] = [r for r in ler("regras") if r.get("ativa") != "N"]
    return _CACHE["regras"]


def taxonomia_txt():
    return "\n".join("%s > %s: %s (ex.: %s)" % (c["categoria"], c["subcategoria"], c.get("descricao"), c.get("exemplos")) for c in categorias())


def sinal_fiscal(it, cnae):
    """Categoria pelo NCM / codigo do servico, reforcada pela atividade do fornecedor."""
    ncm = re.sub(r"\D", "", it.get("ncm") or "")
    sv = it.get("servico") or ""
    melhor, por_cnae = None, None
    for c in categorias():
        if ncm and any(p and ncm.startswith(p.strip()) for p in (c.get("ncm_prefixos") or "").split(",")):
            tam = max(len(p.strip()) for p in c["ncm_prefixos"].split(",") if p.strip() and ncm.startswith(p.strip()))
            if not melhor or tam > melhor[2]:
                melhor = (c["categoria"], c["subcategoria"], tam, "NCM " + ncm[:4])
        if sv and any(p and sv.startswith(p.strip()) for p in (c.get("servico_codigos") or "").split(",")):
            if not melhor or melhor[2] < 4:
                melhor = (c["categoria"], c["subcategoria"], 4, "codigo do servico " + sv[:2] + "." + sv[2:4])
        if cnae and any(p and str(cnae).startswith(p.strip()) for p in (c.get("cnae_prefixos") or "").split(",")):
            por_cnae = (c["categoria"], c["subcategoria"])
    if melhor:
        cert = 85
        if por_cnae and por_cnae[0] == melhor[0]:
            cert = 92
        elif por_cnae:
            cert = 70  # sinais em conflito
        return {"categoria": melhor[0], "subcategoria": melhor[1], "certeza": cert, "fonte": "automatica", "motivo": melhor[3],
                "alternativas": [list(por_cnae)] if por_cnae and por_cnae[0] != melhor[0] else []}
    if por_cnae:
        return {"categoria": por_cnae[0], "subcategoria": por_cnae[1], "certeza": 65, "fonte": "automatica", "motivo": "atividade do fornecedor", "alternativas": []}
    return None


def por_palavras(it):
    d = " " + norm_item(it.get("descricao")) + " "
    melhor = None
    for c in categorias():
        for p in (c.get("palavras") or "").split(","):
            p = norm_item(p)
            if p and (" " + p + " ") in d and (not melhor or len(p) > melhor[2]):
                melhor = (c["categoria"], c["subcategoria"], len(p), p)
    if melhor:
        return {"categoria": melhor[0], "subcategoria": melhor[1], "certeza": 60, "fonte": "automatica", "motivo": "palavra '%s'" % melhor[3], "alternativas": []}
    return None


def classificar_ia(itens, forn, papel="a"):
    validas = set((c["categoria"], c["subcategoria"]) for c in categorias())
    lote = [{"i": i, "descricao": it.get("descricao"), "ncm": it.get("ncm"), "servico": it.get("servico"), "unidade": it.get("unidade")} for i, it in itens]
    if papel == "a":
        sis = "[papel:classificador_a] Voce classifica itens de notas fiscais em categorias de compras (procurement). Use SOMENTE as categorias da taxonomia. Responda somente JSON valido."
    else:
        sis = ("[papel:classificador_b] Voce e o segundo analista de compras e classifica, de forma independente, itens de notas fiscais. Leia a descricao, o NCM ou "
               "codigo de servico e a atividade do fornecedor. Use SOMENTE as categorias da taxonomia. Se o item for ambiguo ou generico, de certeza baixa "
               "(abaixo de 60). Responda somente JSON valido.")
    j = ia(sis,
           json.dumps({"taxonomia": taxonomia_txt(), "fornecedor": {"nome": forn.get("razao_social") or forn.get("nome"), "atividade": forn.get("atividade")},
                       "itens": lote, "formato_resposta": {"itens": [{"i": 0, "categoria": "", "subcategoria": "", "certeza": "0-100",
                                                                     "alternativas": [["categoria", "subcategoria"], ["categoria", "subcategoria"]],
                                                                     "motivo": "frase curta"}]}}, ensure_ascii=False), timeout=60)
    out = {}
    for x in (j or {}).get("itens") or []:
        try:
            i = int(x.get("i"))
        except Exception:
            continue
        par = (str(x.get("categoria") or ""), str(x.get("subcategoria") or ""))
        if par not in validas:
            continue
        alts = [list(a)[:2] for a in (x.get("alternativas") or []) if isinstance(a, (list, tuple)) and tuple(list(a)[:2]) in validas and tuple(list(a)[:2]) != par][:2]
        out[i] = {"categoria": par[0], "subcategoria": par[1], "certeza": max(0, min(95, int(num(x.get("certeza"), 60)))), "fonte": "automatica",
                  "motivo": limpa_txt(x.get("motivo") or "sugestao do agente", 140), "alternativas": alts}
    return out


def combinar_agentes(a, b, f, limite):
    """Dois agentes classificam sem ver a resposta um do outro; o sinal fiscal (NCM/servico/CNAE) e a terceira opiniao.
    Concordancia sobe a certeza (sai da fila de revisao); divergencia vai para a pessoa com as duas opcoes."""
    par = lambda x: (x["categoria"], x["subcategoria"]) if x else None

    def alts(*xs):
        out = []
        for x in xs:
            for p in ([list(par(x))] if x and x.get("subcategoria") else []) + list((x or {}).get("alternativas") or []):
                if p and list(p) not in out:
                    out.append(list(p))
        return out
    ag = dict((k, [x["categoria"], x["subcategoria"], x["certeza"]]) for k, x in (("a", a), ("b", b), ("fiscal", f)) if x)
    if a and b and par(a) == par(b):
        g = dict(a)
        g["certeza"] = min(96, max(a["certeza"], b["certeza"]) + 8)
        g["motivo"] = "dois agentes concordaram (%s)" % a["motivo"]
        if f and par(f) == par(a):
            g["certeza"], g["motivo"] = 97, f["motivo"] + " e dois agentes concordaram"
        elif f:
            g["certeza"] = min(g["certeza"], max(0, limite - 6))
            g["motivo"] += "; conflita com " + f["motivo"]
        g["alternativas"] = [p for p in alts(f, a, b) if tuple(p) != par(g)][:2]
    elif a and b:
        if f and par(f) in (par(a), par(b)):
            g = dict(a if par(a) == par(f) else b)
            g["certeza"] = min(88, max(g["certeza"], f["certeza"]) + 5)
            g["motivo"] = "2 de 3 sinais concordaram (%s e um agente)" % f["motivo"]
        else:
            g = dict(a if a["certeza"] >= b["certeza"] else b)
            g["certeza"] = min(g["certeza"], max(0, limite - 10), 70)
            g["motivo"] = "agentes divergiram: %s x %s" % (a["subcategoria"], b["subcategoria"])
        g["alternativas"] = [p for p in alts(a, b, f) if tuple(p) != par(g)][:2]
    else:
        g = dict(a or b) if (a or b) else None
        if g and f:
            if par(g) == par(f):
                g["certeza"] = min(97, max(g["certeza"], f["certeza"]) + 5)
                g["motivo"] = f["motivo"] + " e descricao"
            else:
                g["certeza"] = min(g["certeza"], 70)
                g["alternativas"] = ([[f["categoria"], f["subcategoria"]]] + g["alternativas"])[:2]
                g["motivo"] = g["motivo"] + "; sinais em conflito (" + f["motivo"] + ")"
        if g:
            g["motivo"] += " (so um agente respondeu)"
    if g:
        g["agentes"] = ag
    return g


def classificar(n, forn, pref, antigos=None):
    """Ordem de regras-de-negocio 2.2: regra do cliente > historico > sinais fiscais > agente de IA > pessoa."""
    limite = int(num(pref.get("certeza_revisao"), 80))
    regras = regras_ativas()
    fdoc = n["forn"]["doc"]
    pendentes = []
    antigos = antigos or {}
    for i, it in enumerate(n["itens"]):
        it["norm"] = norm_item(it.get("descricao"))
        a = antigos.get(it["norm"])
        if a and a.get("fonte") == "pessoa":
            it.update({k: a[k] for k in ("categoria", "subcategoria", "certeza", "fonte", "motivo", "por") if k in a})
            it["alternativas"] = []
            continue
        cand = [r for r in regras if r.get("origem") != "historico" and r.get("fornecedor_doc") in (fdoc, "") and r.get("item_norm") in (it["norm"], "*")]
        cand.sort(key=lambda r: (r.get("fornecedor_doc") == "", r.get("item_norm") == "*"))
        if cand:
            r = cand[0]
            it.update({"categoria": r["categoria"], "subcategoria": r["subcategoria"], "certeza": 100, "fonte": "regra", "motivo": "regra do cliente", "alternativas": []})
            continue
        hist = [r for r in regras if r.get("origem") == "historico" and r.get("fornecedor_doc") == fdoc and r.get("item_norm") == it["norm"]]
        if hist:
            r = hist[0]
            it.update({"categoria": r["categoria"], "subcategoria": r["subcategoria"], "certeza": 95, "fonte": "automatica", "motivo": "mesmo item ja classificado", "alternativas": []})
            continue
        f = sinal_fiscal(it, forn.get("cnae"))
        if f and f["certeza"] >= limite:
            it.update(f)
            continue
        pendentes.append((i, it, f))
    if pendentes:
        res_a, res_b = {}, {}
        lotes = [pendentes[k:k + 25] for k in range(0, len(pendentes), 25)]
        with ThreadPoolExecutor(max_workers=4) as ex:
            fa = [ex.submit(classificar_ia, [(i, it) for i, it, f in l], forn, "a") for l in lotes]
            fb = [ex.submit(classificar_ia, [(i, it) for i, it, f in l], forn, "b") for l in lotes]
            for x in fa:
                res_a.update(x.result())
            for x in fb:
                res_b.update(x.result())
        for i, it, f in pendentes:
            g = combinar_agentes(res_a.get(i), res_b.get(i), f, limite)
            it.update(g or f or por_palavras(it) or {"categoria": "", "subcategoria": "", "certeza": 0, "fonte": "automatica",
                                                     "motivo": "sem sinais suficientes", "alternativas": []})
    for it in n["itens"]:
        it["revisar"] = it.get("fonte") not in ("regra", "pessoa") and (int(num(it.get("certeza"))) < limite or not it.get("subcategoria"))
        if not it.get("alternativas"):
            it["alternativas"] = []


def gravar_historico(n):
    regras = regras_ativas()
    ja = set((r.get("fornecedor_doc"), r.get("item_norm")) for r in regras)
    novos = []
    for it in n["itens"]:
        if it.get("fonte") == "automatica" and int(num(it.get("certeza"))) >= 90 and it.get("subcategoria") and (n["forn"]["doc"], it["norm"]) not in ja:
            ja.add((n["forn"]["doc"], it["norm"]))
            novos.append({"fornecedor_doc": n["forn"]["doc"], "item_norm": it["norm"][:300], "categoria": it["categoria"], "subcategoria": it["subcategoria"],
                          "criada_por": "sistema", "criada_em": agora_txt(), "ativa": "S", "origem": "historico", "aplicacoes": "1"})
    for d in novos[:40]:
        try:
            d["_k"] = gravar("regras", d)
            regras.append(d)
        except Exception:
            pass


# ------------------------------------------------------------ montagem e gravacao
def status_nota(n):
    if n["situacao"] in ("cancelada", "denegada"):
        return "cancelada", "Cancelada"
    if n.get("problema"):
        return "problema", n["problema"]
    if n.get("conferencia"):
        duv = (n.get("leitura_pdf") or {}).get("duvidas") or []
        return "conferencia", ("Conferir so: " + ", ".join(NOME_CAMPO.get(c, c) for c in duv)) if duv else "Aguardando conferencia da leitura do PDF"
    if not any(i.get("gasto") for i in n["itens"]):
        mot = [i.get("motivo_fora") for i in n["itens"] if i.get("motivo_fora")]
        m = max(set(mot), key=mot.count) if mot else "Fora do gasto"
        if n.get("abate_de"):
            m = "Devolucao (abatida da nota %s)" % n["abate_de"]
        return "fora", m
    if any(i.get("revisar") and i.get("gasto") for i in n["itens"]):
        return "revisao", "Aguardando revisao de categoria"
    return "no_gasto", ""


def montar_linha(n, origens, historico, recebida_em):
    st, mot = status_nota(n)
    n["status"] = st
    taxa = n.get("taxa_brl") or 1.0
    conta = st not in ("cancelada", "problema", "conferencia")
    vg = 0.0
    por_cat = {}
    for it in n["itens"]:
        it["valor_brl"] = round(it["valor"] * taxa, 2)
        v = it["valor_brl"] if it.get("gasto") else (-it["valor_brl"] if n.get("abate_de") and it.get("motivo_fora") == "Devolucao" else 0.0)
        it["vg_brl"] = round(v, 2) if conta else 0.0
        vg += it["vg_brl"]
        if it.get("categoria"):
            por_cat[it["categoria"]] = por_cat.get(it["categoria"], 0) + abs(it["valor_brl"])
    dados = {"itens": n["itens"], "totais": n["totais"], "emit": n["emit"], "dest": n["dest"], "pagamento": n["pagamento"], "refs": n["refs"],
             "leitura": n.get("leitura"), "forn": n["forn"], "emitida_pelo_cliente": n.get("emitida_pelo_cliente"), "abate_de": n.get("abate_de", ""),
             "motivos_conferencia": n.get("motivos_conferencia", []), "tp_nf": n.get("tp_nf"), "leitura_pdf": n.get("leitura_pdf")}
    return {"chave_unica": n["chave_unica"], "tipo": n["tipo"], "numero": limpa_txt(n["numero"], 40), "serie": limpa_txt(n["serie"], 10),
            "data_emissao": n["data"], "fornecedor_doc": n["forn"]["doc"], "fornecedor_nome": limpa_txt(n["forn"].get("razao_social") or n["forn"].get("nome"), 200),
            "comprador_doc": n.get("comprador_doc", ""), "pais_fornecedor": n["forn"].get("pais") or "Brasil", "moeda": n["moeda"],
            "valor_total": round(n["totais"].get("total") or 0, 2), "taxa_brl": taxa, "data_taxa": n.get("data_taxa", ""),
            "valor_brl": round((n["totais"].get("total") or 0) * taxa, 2), "status": st, "motivo": limpa_txt(mot, 200), "origens": origens,
            "dados_json": z(dados), "historico_json": z(historico), "recebida_em": recebida_em, "situacao": n["situacao"],
            "alertas": n.get("alertas", []), "natureza": limpa_txt(n.get("natureza"), 120), "valor_gasto_brl": round(vg, 2),
            "categoria_principal": max(por_cat, key=por_cat.get) if por_cat else ""}


def guardar_arquivo(chave_u, nome, formato, origem, b64):
    try:
        bruto = base64.b64decode(b64)
        conteudo = "z:" + base64.urlsafe_b64encode(zlib.compress(bruto, 9)).decode("ascii")
        if len(conteudo) > 65000:
            conteudo = ""
        gravar("arquivos", {"nota_chave": chave_u, "nome": limpa_txt(nome, 200), "tipo": formato, "origem": origem,
                            "conteudo": conteudo or "grande_demais", "recebido_em": agora_txt()})
    except Exception:
        pass


def processar(n, ator, origem, nome, formato, b64, forcar=False, existente=None):
    """Pipeline completo de uma nota ja lida. Devolve o resultado para a tela."""
    pref = cfg("preferencias")
    emps = empresas_cliente()
    definir_partes(n, emps)
    problema, alertas = conferir(n, emps, pref)
    if forcar and problema:
        alertas.append("Entrada forcada: " + problema)
        problema = ""
    n["problema"] = problema
    n["alertas"] = list(dict.fromkeys((n.get("alertas") or []) + alertas))
    n["chave_unica"] = chave_unica(n)
    ex = existente
    if ex is None:
        achou = ler("notas", {"chave_unica": n["chave_unica"]})
        ex = achou[0] if achou else None
    hist = uz(ex.get("historico_json"), []) if ex else []
    origens = uz(ex.get("origens"), []) if ex else []
    antigos = {}
    if ex:
        dex = uz(ex.get("dados_json"), {}) or {}
        antigos = dict((i.get("norm"), i) for i in dex.get("itens") or [] if i.get("fonte") == "pessoa")
        mesmo_dado = dex.get("leitura") == "xml" or n.get("leitura") != "xml"
        if not forcar and mesmo_dado and existente is None and ex.get("status") not in ("problema", "conferencia"):
            if origem not in origens:
                origens.append(origem)
            hist.append({"q": agora_txt(), "o": "Recebida de novo (%s): %s" % (origem, nome[:60]), "a": ator})
            gravar("notas", {"origens": origens, "historico_json": z(hist)}, ex["_k"])
            if formato in ("xml", "pdf", "imagem"):
                guardar_arquivo(n["chave_unica"], nome, formato, origem, b64)
            return {"resultado": "ja_existia", "mensagem": "Nota ja estava no banco; nova origem registrada.", "nota": resumo(ex)}
        if ex.get("situacao") == "cancelada" and n["situacao"] != "cancelada":
            n["situacao"] = "cancelada"
    if n["moeda"] != "BRL" and not n.get("problema"):
        try:
            n["taxa_brl"], n["data_taxa"] = ptax(n["moeda"], n["data"])
        except Falha as e:
            n["problema"] = str(e)
    decidir_gasto(n, pref)
    if any(i.get("motivo_fora") == "Devolucao" for i in n["itens"]) and n["refs"]:
        for ch in n["refs"]:
            o = ler("notas", {"chave_unica": re.sub(r"\D", "", ch)})
            if o:
                n["abate_de"] = o[0].get("numero") or ch[-9:]
                break
    forn = {}
    if not n.get("problema") and not n.get("conferencia"):
        forn = fornecedor_upsert(n["forn"], enriquecer=origem != "Demonstracao")
        n["forn"]["razao_social"] = forn.get("razao_social") or n["forn"].get("nome")
        if n["forn"]["tipo_doc"] == "CPF":
            n["forn"]["nome"] = n["forn"]["razao_social"]
        classificar(n, forn, pref, antigos)
    if origem not in origens:
        origens.append(origem)
    hist.append({"q": agora_txt(), "o": ("Reprocessada" if ex else "Recebida") + " (%s): %s" % (origem, nome[:60]), "a": ator})
    linha = montar_linha(n, origens, hist, ex.get("recebida_em") if ex else agora_txt())
    k = gravar("notas", linha, ex["_k"] if ex else "")
    linha["_k"] = k
    if formato in ("xml", "pdf", "imagem"):
        guardar_arquivo(n["chave_unica"], nome, formato, origem, b64)
    if not n.get("problema") and linha["status"] not in ("conferencia", "cancelada"):
        gravar_historico(n)
    auditar("nota", n["chave_unica"], "recebida" if not ex else "reprocessada", ator, "%s %s %s" % (n["tipo"], n["numero"], linha["status"]))
    res = "problema" if linha["status"] == "problema" else ("conferencia" if linha["status"] == "conferencia" else ("atualizada" if ex else "nova"))
    return {"resultado": res, "mensagem": linha["motivo"], "nota": resumo(linha)}


def resumo(l):
    return {"_k": l.get("_k"), "chave_unica": l.get("chave_unica"), "numero": l.get("numero"), "tipo": l.get("tipo"), "fornecedor": l.get("fornecedor_nome"),
            "valor": num(l.get("valor_total")), "moeda": l.get("moeda"), "status": l.get("status"), "motivo": l.get("motivo")}


def cancelar(ev, ator, origem):
    ch = ev["chave"]
    alvo = ler("notas", {"chave_unica": ch}) or ler("notas", {"chave_unica": "NFSE" + ch})
    if not alvo:
        d = {"chave_unica": ch if len(ch) == 44 else "NFSE" + ch, "tipo": "NF-e" if len(ch) == 44 else "NFS-e", "numero": ch[25:34].lstrip("0") if len(ch) == 44 else "",
             "data_emissao": "", "status": "cancelada", "motivo": "Cancelamento recebido antes da nota", "situacao": "cancelada", "origens": [origem],
             "historico_json": z([{"q": agora_txt(), "o": "Cancelamento recebido antes da nota", "a": ator}]), "recebida_em": agora_txt(), "valor_gasto_brl": "0"}
        k = gravar("notas", d)
        return {"resultado": "cancelamento", "mensagem": "Cancelamento registrado; a nota ficara cancelada quando chegar.", "nota": dict(d, _k=k)}
    a = alvo[0]
    if a.get("situacao") == "cancelada":
        return {"resultado": "ja_existia", "mensagem": "Nota ja estava cancelada.", "nota": resumo(a)}
    dados = uz(a.get("dados_json"), {}) or {}
    for it in dados.get("itens") or []:
        it["gasto"], it["motivo_fora"], it["vg_brl"] = False, "Cancelada", 0.0
    hist = uz(a.get("historico_json"), []) or []
    hist.append({"q": agora_txt(), "o": "Cancelada (evento de cancelamento em %s)" % data_br(ev.get("data")), "a": ator})
    gravar("notas", {"status": "cancelada", "motivo": "Cancelada", "situacao": "cancelada", "valor_gasto_brl": "0", "dados_json": z(dados), "historico_json": z(hist)}, a["_k"])
    auditar("nota", ch, "cancelada", ator, "evento de cancelamento")
    return {"resultado": "cancelamento", "mensagem": "Nota %s cancelada e retirada do gasto." % a.get("numero"), "nota": dict(resumo(a), status="cancelada")}


def receber_arquivo(nome, formato, b64, origem, ator):
    formato = (formato or "").lower()
    if formato == "xml":
        n, tipo = ler_xml(base64.b64decode(b64))
        if tipo == "evento":
            if n.get("evento") == "cancelamento":
                return cancelar(n, ator, origem)
            return {"resultado": "nao_e_nota", "mensagem": "Evento sem efeito no gasto (%s)." % (n.get("motivo") or n.get("tipo") or "")}
        if tipo == "nao_e_nota":
            return {"resultado": "nao_e_nota", "mensagem": "Nao e nota fiscal."}
        if tipo == "ilegivel":
            return {"resultado": "ilegivel", "mensagem": "Nao conseguimos ler este arquivo. Reenvie o XML da nota."}
        return processar(n, ator, origem, nome, "xml", b64)
    if formato in ("pdf", "imagem"):
        texto = ocr(formato, b64)
        if not texto.strip():
            return {"resultado": "ilegivel", "mensagem": "Nao conseguimos ler este arquivo. Reenvie o XML ou um PDF mais nitido."}
        n, confiavel, motivos = ler_pdf(texto)
        if n is None:
            if "nao parece nota fiscal" in motivos:
                return {"resultado": "nao_e_nota", "mensagem": "Nao e nota fiscal."}
            n = nota_vazia("PDF")
            n["leitura"] = "pdf"
        n["conferencia"] = not confiavel
        n["motivos_conferencia"] = motivos
        lp = n.get("leitura_pdf") or {}
        n["alertas"] = (["Lida de PDF em camadas (2 leitores IA + regras%s) - confianca %d%%" % (" + arbitro" if any(
            (x or {}).get("status") == "arbitrado" for x in (lp.get("campos") or {}).values()) else "", lp.get("confianca") or 0)] if lp else ["Lida de PDF"]) + \
            (n.get("notas_leitura") or [])
        r = processar(n, ator, origem, nome, formato, b64)
        if lp:
            r["leitura"] = {"confianca": lp.get("confianca"), "duvidas": lp.get("duvidas") or [], "camadas": lp.get("camadas") or []}
        return r
    raise Falha("Formato nao suportado: %s" % formato)


def principal():
    acao = str(B.get("acao") or "")
    if acao in ("enviar", "conferir", "reprocessar"):
        u = usuario_atual()
        exige(u, "analista", "fiscal", "admin")
        ator = u["op"]
        if acao == "enviar":
            formato = str(B.get("formato") or "")
            nome = limpa_txt(B.get("nome") or "arquivo", 200)
            origem = "Demonstracao" if B.get("demo") == "S" and "admin" in u["perfis"] else "Upload"
            if formato == "registro":
                n = ler_registro(B.get("registro") or {})
                r = processar(n, ator, origem, nome, "registro", "")
            else:
                r = receber_arquivo(nome, formato, str(B.get("conteudo") or ""), origem, ator)
            return resposta_ok(**r)
        ch = str(B.get("chave_unica") or "")
        ex = ler("notas", {"chave_unica": ch})
        if not ex:
            raise Falha("Nota nao encontrada.")
        ex = ex[0]
        dados = uz(ex.get("dados_json"), {}) or {}
        if acao == "conferir":
            campos_p = B.get("campos")
            lp = dados.get("leitura_pdf")
            its_pdf = None
            if isinstance(campos_p, dict) and lp:
                reg, its_pdf, lp = registro_conferido(ex, dados, campos_p, B.get("itens"), ator)
            else:
                reg = B.get("registro") or {}
                if lp:
                    lp = dict(lp, duvidas=[], conferida_por=str(ator), conferida_em=agora_txt())
            n = ler_registro(reg)
            if its_pdf:
                aplicar_itens_pdf(n, its_pdf)
            n["leitura"] = "pdf"
            n["tipo"] = reg.get("tipo") or ex.get("tipo") or "PDF"
            n["alertas"] = ["Lida de PDF e conferida por pessoa"]
            if lp:
                n["leitura_pdf"] = lp
            forcar = False
        else:
            forcar = B.get("forcar") == "S"
            if forcar:
                exige(u, "fiscal", "admin")
                if not str(B.get("justificativa") or "").strip():
                    raise Falha("Informe a justificativa para forcar a entrada.")
            reg = {"tipo": ex.get("tipo"), "numero": ex.get("numero"), "serie": ex.get("serie"), "data": ex.get("data_emissao"),
                   "chave": ex.get("chave_unica") if len(ex.get("chave_unica") or "") == 44 else "", "moeda": ex.get("moeda"),
                   "fornecedor_doc": (dados.get("emit") or {}).get("doc"), "fornecedor_nome": (dados.get("emit") or {}).get("nome"),
                   "comprador_doc": (dados.get("dest") or {}).get("doc"), "pais": (dados.get("emit") or {}).get("pais"),
                   "valor_total": (dados.get("totais") or {}).get("total"), "itens": []}
            n = ler_registro(reg)
            n.update({"tipo": ex.get("tipo"), "emit": dados.get("emit") or n["emit"], "dest": dados.get("dest") or n["dest"], "totais": dados.get("totais") or n["totais"],
                      "itens": [dict(i) for i in dados.get("itens") or []], "refs": dados.get("refs") or [], "pagamento": dados.get("pagamento") or [],
                      "leitura": dados.get("leitura") or "registro", "situacao": ex.get("situacao") or "autorizada", "tp_nf": dados.get("tp_nf") or "1",
                      "natureza": ex.get("natureza"), "conferencia": ex.get("status") == "conferencia" and not forcar, "leitura_pdf": dados.get("leitura_pdf")})
            if not n["itens"]:
                raise Falha("Esta nota nao tem dados lidos; reenvie o arquivo.")
        if n.get("leitura") == "pdf" and acao == "conferir":
            n["chave"] = re.sub(r"\D", "", str(reg.get("chave") or ""))
        r = processar(n, ator, "Conferencia" if acao == "conferir" else "Reprocessamento", "conferencia" if acao == "conferir" else "reprocessamento",
                      "registro", "", forcar=forcar, existente=ex)
        if forcar:
            auditar("nota", ch, "entrada_forcada", ator, B.get("justificativa"))
        return resposta_ok(**r)
    if acao == "interno_xml":
        # XML baixado pelo Maestro Certificado e SEFAZ (assinado com o segredo do app, janela de 10 min)
        b64 = str(B.get("conteudo") or "")
        ts = str(B.get("ts") or "0")
        esp = assinar("interno|" + ts + "|" + hashlib.sha256(b64.encode("ascii", "ignore")).hexdigest()[:32])
        if not (ts.isdigit() and abs(time.time() - int(ts)) < 600 and hmac.compare_digest(esp, str(B.get("sig") or ""))):
            raise Falha("Acesso negado.")
        origem = str(B.get("origem") or "Busca automatica")[:40]
        return resposta_ok(**receber_arquivo(limpa_txt(B.get("nome") or "sefaz.xml", 120), "xml", b64, origem, "Busca automatica"))
    if acao == "erp_notas":
        chave = cfg("erp_chave")
        if not chave or not hmac.compare_digest(str(chave), str(B.get("chave_erp") or "")):
            raise Falha("Chave de integracao invalida.")
        if not cfg("entradas").get("erp"):
            raise Falha("Entrada por ERP desligada em Configuracoes.")
        out = []
        for reg in (B.get("notas") or [])[:20]:
            try:
                out.append(processar(ler_registro(reg), "ERP", "ERP", "registro ERP", "registro", ""))
            except Falha as e:
                out.append({"resultado": "erro", "mensagem": str(e)})
        return resposta_ok(resultados=out)
    # mailhook: o Maestro recebe o e-mail; procura anexos XML/PDF no corpo recebido
    anexos = []
    for k in ("attachments", "anexos", "files", "Attachments"):
        if isinstance(B.get(k), list):
            anexos = B.get(k)
    if anexos:
        if not cfg("entradas").get("email"):
            raise Falha("Entrada por e-mail desligada.")
        out = []
        for a in anexos[:20]:
            nome = str(a.get("name") or a.get("filename") or a.get("nome") or "anexo")
            b64 = str(a.get("base64") or a.get("content") or a.get("conteudo") or "")
            ext = nome.lower().rsplit(".", 1)[-1]
            fm = {"xml": "xml", "pdf": "pdf", "png": "imagem", "jpg": "imagem", "jpeg": "imagem"}.get(ext)
            if not fm or not b64:
                continue
            try:
                out.append(receber_arquivo(nome, fm, b64, "E-mail", "E-mail"))
            except Falha as e:
                out.append({"resultado": "erro", "mensagem": str(e)})
        auditar("entrada", "email", "email_recebido", "E-mail", "%d anexo(s)" % len(out))
        return resposta_ok(resultados=out)
    raise Falha("Acao desconhecida.")
