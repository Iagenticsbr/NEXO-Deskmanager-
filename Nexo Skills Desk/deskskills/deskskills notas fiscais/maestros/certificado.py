# =====================================================================
# NexoSpend NF - Certificado e SEFAZ
# Guarda o certificado digital A1 da empresa (cifrado com AES-GCM) e busca
# as notas emitidas contra o CNPJ:
#   NF-e  : NFeDistribuicaoDFe (Ambiente Nacional), com ciencia da operacao
#           opcional (evento 210210) para obter o XML completo.
#   NFS-e : Ambiente de Dados Nacional (ADN) da NFS-e.
# Cada XML baixado vai para o Recebimento (mesmas conferencias do upload).
# acoes: cert_status, cert_salvar, cert_opcoes, cert_remover, buscar_agora (ticket)
#        cron (chave interna, agendado de hora em hora)
# Este modulo nao passa pelo acentuador automatico: textos ja acentuados.
# =====================================================================
import os, gzip, secrets
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

URL_DIST = "https://www1.nfe.fazenda.gov.br/NFeDistribuicaoDFe/NFeDistribuicaoDFe.asmx"
URL_EVENTO = "https://www.nfe.fazenda.gov.br/NFeRecepcaoEvento4/NFeRecepcaoEvento4.asmx"
URLS_ADN = ("https://adn.nfse.gov.br/contribuintes/DFe/", "https://adn.nfse.gov.br/contribuinte/DFe/")
NS_NFE = "http://www.portalfiscal.inf.br/nfe"
NS_DS = "http://www.w3.org/2000/09/xmldsig#"
UFS = {"RO": "11", "AC": "12", "AM": "13", "RR": "14", "PA": "15", "AP": "16", "TO": "17", "MA": "21", "PI": "22", "CE": "23", "RN": "24", "PB": "25",
       "PE": "26", "AL": "27", "SE": "28", "BA": "29", "MG": "31", "ES": "32", "RJ": "33", "SP": "35", "PR": "41", "SC": "42", "RS": "43", "MS": "50",
       "MT": "51", "GO": "52", "DF": "53"}
ORCAMENTO_S = 45
MAX_PENDENTES = 400


# ------------------------------------------------------------ cofre do certificado
def chave_cofre():
    return hashlib.sha256((NX["segredo"] + "|certificado-a1").encode("utf-8")).digest()


def cifrar(obj):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = secrets.token_bytes(12)
    ct = AESGCM(chave_cofre()).encrypt(nonce, json.dumps(obj).encode("utf-8"), b"nexospend-cert")
    return base64.b64encode(nonce + ct).decode("ascii")


def decifrar(txt):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    bruto = base64.b64decode(txt)
    return json.loads(AESGCM(chave_cofre()).decrypt(bruto[:12], bruto[12:], b"nexospend-cert").decode("utf-8"))


def abrir_pfx(pfx_bytes, senha):
    from cryptography.hazmat.primitives.serialization import pkcs12
    try:
        chave, cert, extras = pkcs12.load_key_and_certificates(pfx_bytes, (senha or "").encode("utf-8"))
    except ValueError:
        raise Falha("Senha do certificado incorreta ou arquivo inválido.")
    except Exception as e:
        raise Falha("Não consegui abrir o certificado (%s)." % type(e).__name__)
    if chave is None or cert is None:
        raise Falha("O arquivo não contém a chave privada. Envie o certificado A1 completo (.pfx ou .p12).")
    return chave, cert, extras or []


def info_cert(cert):
    from cryptography.x509.oid import NameOID, ExtensionOID
    cn = ""
    try:
        cn = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value
    except Exception:
        pass
    cnpj = ""
    m = re.search(r":(\d{14})\b", cn)
    if m:
        cnpj = m.group(1)
    if not cnpj:
        try:
            san = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME).value
            for g in san:
                oid = getattr(getattr(g, "type_id", None), "dotted_string", "")
                if oid == "2.16.76.1.3.3":
                    m = re.search(rb"(\d{14})", g.value)
                    if m:
                        cnpj = m.group(1).decode()
        except Exception:
            pass
    if not cnpj:
        m = re.search(r"(\d{14})", cn)
        cnpj = m.group(1) if m else ""
    try:
        fim = cert.not_valid_after_utc
        ini = cert.not_valid_before_utc
    except AttributeError:
        fim = cert.not_valid_after
        ini = cert.not_valid_before
    emissor = ""
    try:
        emissor = cert.issuer.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value
    except Exception:
        pass
    titular = re.sub(r":\d{11,14}$", "", cn).strip()
    return {"cnpj": cnpj, "titular": titular[:120], "emissor": emissor[:120], "valido_de": ini.strftime("%Y-%m-%d"), "valido_ate": fim.strftime("%Y-%m-%d"),
            "serie": format(cert.serial_number, "x")[:40]}


class Credencial(object):
    """Arquivos PEM temporarios (0600) para o mTLS; apagados ao sair."""

    def __init__(self):
        cof = cfg("certificado_cofre")
        if not cof:
            raise Falha("Nenhum certificado cadastrado. Envie o certificado A1 em Configurações > Certificado e SEFAZ.")
        seg = decifrar(cof)
        from cryptography.hazmat.primitives import serialization
        self.chave, self.cert, extras = abrir_pfx(base64.b64decode(seg["pfx"]), seg.get("senha", ""))
        self.der = self.cert.public_bytes(serialization.Encoding.DER)
        pem_cert = self.cert.public_bytes(serialization.Encoding.PEM) + b"".join(x.public_bytes(serialization.Encoding.PEM) for x in extras)
        pem_key = self.chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        base = "/tmp/nxs_" + secrets.token_hex(8)
        self.arq_cert, self.arq_key = base + "_c.pem", base + "_k.pem"
        for caminho, dados in ((self.arq_cert, pem_cert), (self.arq_key, pem_key)):
            fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            os.write(fd, dados)
            os.close(fd)
        self.sessao = requests.Session()
        self.sessao.cert = (self.arq_cert, self.arq_key)

    def fechar(self):
        for c in (self.arq_cert, self.arq_key):
            try:
                os.remove(c)
            except Exception:
                pass


# ------------------------------------------------------------ estado
def estado():
    e = cfg("sefaz_estado") or {}
    e.setdefault("nfe", {})
    e.setdefault("nfse", {})
    e.setdefault("pendentes", [])
    e.setdefault("log", [])
    return e


def registrar(e, fonte, texto, erro=False):
    e["log"] = ([{"q": agora_txt(), "f": fonte, "t": limpa_txt(texto, 240), "erro": bool(erro)}] + (e.get("log") or []))[:30]


def salvar_estado(e):
    e["pendentes"] = (e.get("pendentes") or [])[-MAX_PENDENTES:]
    cfg_set("sefaz_estado", e, "sefaz")


def opcoes():
    o = cfg("sefaz_opcoes") or {}
    return {"uf": o.get("uf") or "SP", "busca_nfe": o.get("busca_nfe", True), "busca_nfse": o.get("busca_nfse", True), "ciencia": bool(o.get("ciencia", False))}


# ------------------------------------------------------------ envio ao Recebimento
def para_recebimento(itens):
    """itens: lista de (nome, xml_bytes, origem). Devolve contagem por resultado."""
    cont = {}

    def um(t):
        nome, xmlb, origem = t
        b64 = base64.b64encode(xmlb).decode("ascii")
        ts = str(int(time.time()))
        sig = assinar("interno|" + ts + "|" + hashlib.sha256(b64.encode("ascii")).hexdigest()[:32])
        try:
            r = requests.post(NX["urls"]["recebimento"], json={"acao": "interno_xml", "ts": ts, "sig": sig, "nome": nome, "conteudo": b64, "origem": origem}, timeout=120)
            j = r.json()
            j = j.get("resultado", j) if isinstance(j, dict) and isinstance(j.get("resultado"), dict) else j
            return str(j.get("resultado") or ("erro: " + str(j.get("erro") or "")[:60]))
        except Exception as e:
            return "erro: " + type(e).__name__
    with ThreadPoolExecutor(max_workers=4) as ex:
        for res in ex.map(um, itens):
            cont[res] = cont.get(res, 0) + 1
    return cont


def recalcular_motor():
    try:
        requests.post(NX["urls"]["motor"], json={"acao": "interno", "chave": assinar("recalc-interno")}, timeout=150)
    except Exception:
        pass


def raiz(doc):
    return so_doc(doc)[:8]


def emitente_xml(xmlb):
    """CNPJ do emitente/prestador de um XML de nota (para nao trazer notas emitidas pela propria empresa)."""
    try:
        root = ET.fromstring(xmlb)
    except Exception:
        return ""
    for el in root.iter():
        t = el.tag.split("}")[-1]
        if t in ("emit", "prest", "Prestador", "PrestadorServico"):
            for f in el.iter():
                if f.tag.split("}")[-1] in ("CNPJ", "Cnpj", "CPF", "Cpf") and (f.text or "").strip():
                    return so_doc(f.text)
    return ""


# ------------------------------------------------------------ NF-e: distribuicao DF-e
def soap12(conteudo, ns_wsdl, metodo=None):
    corpo = (metodo % conteudo) if metodo else conteudo
    return ('<?xml version="1.0" encoding="utf-8"?><soap12:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
            'xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:soap12="http://www.w3.org/2003/05/soap-envelope"><soap12:Body>' + corpo +
            '</soap12:Body></soap12:Envelope>').encode("utf-8")


def dist_dfe(cred, cnpj, uf, filtro):
    inner = ('<distDFeInt xmlns="' + NS_NFE + '" versao="1.01"><tpAmb>1</tpAmb><cUFAutor>' + UFS.get(uf, "35") + '</cUFAutor><CNPJ>' + cnpj + '</CNPJ>' +
             filtro + '</distDFeInt>')
    env = soap12('<nfeDistDFeInteresse xmlns="http://www.portalfiscal.inf.br/nfe/wsdl/NFeDistribuicaoDFe"><nfeDadosMsg>' + inner + '</nfeDadosMsg></nfeDistDFeInteresse>', "")
    r = cred.sessao.post(URL_DIST, data=env, timeout=60, headers={
        "Content-Type": 'application/soap+xml; charset=utf-8; action="http://www.portalfiscal.inf.br/nfe/wsdl/NFeDistribuicaoDFe/nfeDistDFeInteresse"'})
    if r.status_code != 200:
        raise Falha("SEFAZ respondeu HTTP %d. %s" % (r.status_code, "Confira se o certificado é ICP-Brasil e está válido." if r.status_code in (401, 403) else ""))
    root = ET.fromstring(r.content)
    ret = None
    for el in root.iter():
        if el.tag.split("}")[-1] == "retDistDFeInt":
            ret = el
            break
    if ret is None:
        raise Falha("Resposta inesperada da SEFAZ.")

    def campo(n):
        for el in ret:
            if el.tag.split("}")[-1] == n:
                return (el.text or "").strip()
        return ""
    docs = []
    for el in ret.iter():
        if el.tag.split("}")[-1] == "docZip":
            try:
                docs.append({"nsu": el.get("NSU"), "schema": el.get("schema") or "", "xml": gzip.decompress(base64.b64decode(el.text or ""))})
            except Exception:
                pass
    return {"cstat": campo("cStat"), "motivo": campo("xMotivo"), "ult": campo("ultNSU"), "max": campo("maxNSU"), "docs": docs}


def resumo_nfe(xmlb):
    root = ET.fromstring(xmlb)
    d = {}
    for el in root.iter():
        t = el.tag.split("}")[-1]
        if t in ("chNFe", "CNPJ", "CPF", "xNome", "dhEmi", "vNF", "cSitNFe", "tpNF") and t not in d:
            d[t] = (el.text or "").strip()
    return d


def tratar_docs(docs, nosso, e, saida, fonte):
    for d in docs:
        sc = d["schema"]
        if sc.startswith("resNFe"):
            r = resumo_nfe(d["xml"])
            ch = r.get("chNFe") or ""
            if not ch or raiz(r.get("CNPJ") or r.get("CPF")) == raiz(nosso):
                continue
            if r.get("cSitNFe") == "3":
                continue
            if not [p for p in e["pendentes"] if p.get("ch") == ch]:
                e["pendentes"].append({"ch": ch, "emit": so_doc(r.get("CNPJ") or r.get("CPF")), "nome": limpa_txt(r.get("xNome"), 80),
                                       "valor": num(r.get("vNF")), "data": (r.get("dhEmi") or "")[:10], "visto": agora_txt(), "ciencia": "", "tent": 0})
        elif sc.startswith("procNFe") or sc.startswith("procEventoNFe"):
            if sc.startswith("procNFe"):
                if raiz(emitente_xml(d["xml"])) == raiz(nosso):
                    continue
                ch = (resumo_nfe(d["xml"]).get("chNFe") or "")
                e["pendentes"] = [p for p in e["pendentes"] if p.get("ch") != ch]
            saida.append(("NFe_%s.xml" % (d.get("nsu") or ""), d["xml"], fonte))


def assinar_evento(cred, inf_xml):
    """Assinatura XMLDSig (RSA-SHA1, C14N) exigida no evento da NF-e.
    Os textos sao montados ja na forma canonica (sem tags vazias auto-fechadas, xmlns antes dos atributos),
    entao o C14N e o proprio texto: nao depende de biblioteca de canonicalizacao."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    ref = re.search(r'Id="([^"]+)"', inf_xml).group(1)
    canon_inf = inf_xml.replace("<infEvento ", '<infEvento xmlns="' + NS_NFE + '" ', 1)
    dig = base64.b64encode(hashlib.sha1(canon_inf.encode("utf-8")).digest()).decode()
    si = ('<SignedInfo xmlns="' + NS_DS + '"><CanonicalizationMethod Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"></CanonicalizationMethod>'
          '<SignatureMethod Algorithm="http://www.w3.org/2000/09/xmldsig#rsa-sha1"></SignatureMethod><Reference URI="#' + ref + '"><Transforms>'
          '<Transform Algorithm="http://www.w3.org/2000/09/xmldsig#enveloped-signature"></Transform><Transform Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"></Transform>'
          '</Transforms><DigestMethod Algorithm="http://www.w3.org/2000/09/xmldsig#sha1"></DigestMethod><DigestValue>' + dig + '</DigestValue></Reference></SignedInfo>')
    assin = cred.chave.sign(si.encode("utf-8"), padding.PKCS1v15(), hashes.SHA1())
    return ('<evento xmlns="' + NS_NFE + '" versao="1.00">' + inf_xml + '<Signature xmlns="' + NS_DS + '">' + si + '<SignatureValue>' + base64.b64encode(assin).decode() +
            '</SignatureValue><KeyInfo><X509Data><X509Certificate>' + base64.b64encode(cred.der).decode() + '</X509Certificate></X509Data></KeyInfo></Signature></evento>')


def ciencia(cred, cnpj, chaves):
    """Registra a ciencia da operacao (210210) em ate 20 notas. Devolve dict chave -> (cStat, motivo)."""
    dh = agora().strftime("%Y-%m-%dT%H:%M:%S") + "-03:00"
    desc = " ".join(["Ciencia", "da", "Operacao"])
    evs = []
    for ch in chaves[:20]:
        inf = ('<infEvento Id="ID210210' + ch + '01"><cOrgao>91</cOrgao><tpAmb>1</tpAmb><CNPJ>' + cnpj + '</CNPJ><chNFe>' + ch + '</chNFe><dhEvento>' + dh +
               '</dhEvento><tpEvento>210210</tpEvento><nSeqEvento>1</nSeqEvento><verEvento>1.00</verEvento><detEvento versao="1.00"><descEvento>' + desc +
               '</descEvento></detEvento></infEvento>')
        evs.append(assinar_evento(cred, inf))
    lote = '<envEvento xmlns="' + NS_NFE + '" versao="1.00"><idLote>' + str(int(time.time()))[-15:] + '</idLote>' + "".join(evs) + '</envEvento>'
    env = soap12('<nfeDadosMsg xmlns="http://www.portalfiscal.inf.br/nfe/wsdl/NFeRecepcaoEvento4">' + lote + '</nfeDadosMsg>', "")
    r = cred.sessao.post(URL_EVENTO, data=env, timeout=60, headers={"Content-Type": "application/soap+xml; charset=utf-8"})
    if r.status_code != 200:
        raise Falha("Registro da ciência recusado (HTTP %d)." % r.status_code)
    out = {}
    root = ET.fromstring(r.content)
    for el in root.iter():
        if el.tag.split("}")[-1] == "infEvento":
            v = dict((x.tag.split("}")[-1], (x.text or "").strip()) for x in el)
            if v.get("chNFe"):
                out[v["chNFe"]] = (v.get("cStat"), v.get("xMotivo"))
    if not out:
        for el in root.iter():
            if el.tag.split("}")[-1] == "xMotivo":
                raise Falha("SEFAZ: " + (el.text or ""))
    return out


def ciclo_nfe(cred, cnpj, op, e, saida):
    s = e["nfe"]
    bloq = s.get("bloqueado_ate") or ""
    if bloq and bloq > agora_txt():
        registrar(e, "NF-e", "Aguardando a janela da SEFAZ até " + data_br(bloq) + " " + bloq[11:16] + " (regra de consumo).")
        return
    ult = re.sub(r"\D", "", str(s.get("ult_nsu") or "0")).zfill(15)
    chamadas, novos = 0, 0
    while time.time() - T0 < ORCAMENTO_S and chamadas < 12:
        r = dist_dfe(cred, cnpj, op["uf"], "<distNSU><ultNSU>" + ult + "</ultNSU></distNSU>")
        chamadas += 1
        s.update({"cstat": r["cstat"], "motivo": r["motivo"], "ultima": agora_txt()})
        if r["cstat"] == "656":
            s["bloqueado_ate"] = (agora() + datetime.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
            registrar(e, "NF-e", "SEFAZ pediu para aguardar 1 hora (consumo indevido).", True)
            break
        if r["cstat"] not in ("137", "138"):
            registrar(e, "NF-e", "SEFAZ: %s %s" % (r["cstat"], r["motivo"]), True)
            break
        if r["ult"]:
            ult = r["ult"]
        s["ult_nsu"], s["max_nsu"] = ult, r["max"]
        novos += len(r["docs"])
        tratar_docs(r["docs"], cnpj, e, saida, "Busca automática SEFAZ")
        if r["cstat"] == "137" or not r["max"] or ult >= r["max"]:
            s["bloqueado_ate"] = (agora() + datetime.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
            break
    registrar(e, "NF-e", "%d consulta(s), %d documento(s) novo(s). Último NSU %s de %s." % (chamadas, novos, s.get("ult_nsu") or "0", s.get("max_nsu") or "0"))
    # ciencia da operacao (opcional) e download do XML completo
    if op["ciencia"]:
        sem = [p["ch"] for p in e["pendentes"] if not p.get("ciencia")][:20]
        if sem and time.time() - T0 < ORCAMENTO_S:
            try:
                res = ciencia(cred, cnpj, sem)
                ok = 0
                for p in e["pendentes"]:
                    st = res.get(p["ch"])
                    if st and st[0] in ("135", "136", "573"):
                        p["ciencia"] = agora_txt()
                        ok += 1
                    elif st:
                        p["tent"] = p.get("tent", 0) + 1
                        p["erro"] = limpa_txt("%s %s" % st, 120)
                registrar(e, "NF-e", "Ciência da operação registrada em %d nota(s)." % ok)
            except Falha as x:
                registrar(e, "NF-e", str(x), True)
        prontas = [p for p in e["pendentes"] if p.get("ciencia") and p.get("tent", 0) < 6][:8]
        for p in prontas:
            if time.time() - T0 > ORCAMENTO_S:
                break
            try:
                r = dist_dfe(cred, cnpj, op["uf"], "<consChNFe><chNFe>" + p["ch"] + "</chNFe></consChNFe>")
            except Falha as x:
                registrar(e, "NF-e", str(x), True)
                break
            if r["cstat"] == "656":
                s["bloqueado_ate"] = (agora() + datetime.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
                break
            p["tent"] = p.get("tent", 0) + 1
            tratar_docs(r["docs"], cnpj, e, saida, "Busca automática SEFAZ")


# ------------------------------------------------------------ NFS-e: Ambiente de Dados Nacional
def ciclo_nfse(cred, cnpj, e, saida):
    s = e["nfse"]
    nsu = int(num(s.get("ult_nsu"), 0))
    lotes, novos = 0, 0
    base = s.get("url") or URLS_ADN[0]
    while time.time() - T0 < ORCAMENTO_S and lotes < 10:
        try:
            r = cred.sessao.get(base + str(nsu + 1), params={"cnpjConsulta": cnpj, "lote": "true"}, timeout=50, headers={"Accept": "application/json"})
        except requests.exceptions.SSLError as x:
            registrar(e, "NFS-e", "O Ambiente Nacional recusou a conexão segura (%s)." % str(x)[:90], True)
            break
        if r.status_code == 404 and base == URLS_ADN[0] and not lotes:
            base = URLS_ADN[1]
            continue
        lotes += 1
        s["ultima"] = agora_txt()
        if r.status_code in (204, 404):
            s["status"] = "Nenhum documento novo"
            break
        if r.status_code != 200:
            s["status"] = "HTTP %d" % r.status_code
            registrar(e, "NFS-e", "Ambiente Nacional respondeu HTTP %d: %s" % (r.status_code, (r.text or "")[:120]), True)
            break
        try:
            j = r.json()
        except Exception:
            registrar(e, "NFS-e", "Resposta inesperada do Ambiente Nacional.", True)
            break
        s["url"] = base
        s["status"] = str(j.get("StatusProcessamento") or "")
        lote = j.get("LoteDFe") or []
        if not lote:
            break
        for d in lote:
            nsu = max(nsu, int(num(d.get("NSU"), nsu)))
            try:
                xmlb = gzip.decompress(base64.b64decode(d.get("ArquivoXml") or ""))
            except Exception:
                continue
            if raiz(emitente_xml(xmlb)) == raiz(cnpj):
                continue
            novos += 1
            saida.append(("NFSe_%s.xml" % (d.get("ChaveAcesso") or d.get("NSU")), xmlb, "Busca automática NFS-e"))
        s["ult_nsu"] = nsu
    registrar(e, "NFS-e", "%d lote(s) consultado(s), %d documento(s) de serviço novo(s). Último NSU %d." % (lotes, novos, nsu))


# ------------------------------------------------------------ sincronizacao
def sincronizar(origem):
    meta = cfg("certificado") or {}
    if not meta.get("cnpj"):
        raise Falha("Nenhum certificado cadastrado.")
    if meta.get("valido_ate", "") < hoje().isoformat():
        raise Falha("O certificado venceu em %s. Envie um certificado novo." % data_br(meta.get("valido_ate")))
    op = opcoes()
    e = estado()
    saida = []
    cred = Credencial()
    try:
        if op["busca_nfe"]:
            try:
                ciclo_nfe(cred, meta["cnpj"], op, e, saida)
            except Falha as x:
                registrar(e, "NF-e", str(x), True)
            except Exception as x:
                registrar(e, "NF-e", "Falha na consulta: %s" % type(x).__name__, True)
        if op["busca_nfse"] and time.time() - T0 < ORCAMENTO_S:
            try:
                ciclo_nfse(cred, meta["cnpj"], e, saida)
            except Falha as x:
                registrar(e, "NFS-e", str(x), True)
            except Exception as x:
                registrar(e, "NFS-e", "Falha na consulta: %s" % type(x).__name__, True)
    finally:
        cred.fechar()
    cont = para_recebimento(saida) if saida else {}
    novas = sum(v for k, v in cont.items() if k in ("nova", "atualizada", "cancelamento", "conferencia"))
    if saida:
        registrar(e, "Banco de notas", "%d XML(s) enviados ao banco: %s." % (len(saida), ", ".join("%d %s" % (v, k) for k, v in sorted(cont.items()))))
    e["ultima_execucao"] = {"q": agora_txt(), "origem": origem, "xmls": len(saida), "novas": novas}
    salvar_estado(e)
    if novas:
        recalcular_motor()
        avisar("perfil:fiscal", "sefaz", "%d nota(s) nova(s) chegaram pela busca automática." % novas, "tela:notas")
    return e, cont


# ------------------------------------------------------------ acoes
def status_publico():
    meta = cfg("certificado") or {}
    e = estado()
    dias = None
    if meta.get("valido_ate"):
        dias = (dt(meta["valido_ate"]) - hoje()).days
    pend = e.get("pendentes") or []
    return {"tem_certificado": bool(meta.get("cnpj")), "certificado": {k: meta.get(k) for k in ("cnpj", "titular", "emissor", "valido_de", "valido_ate", "enviado_por", "enviado_em")},
            "cnpj_fmt": mascara_doc(meta.get("cnpj")) if meta.get("cnpj") else "", "dias_validade": dias, "opcoes": opcoes(),
            "nfe": e["nfe"], "nfse": e["nfse"], "pendentes": {"total": len(pend), "sem_ciencia": sum(1 for p in pend if not p.get("ciencia")),
                                                               "valor": round(sum(num(p.get("valor")) for p in pend), 2), "lista": pend[-15:]},
            "log": e.get("log") or [], "ultima_execucao": e.get("ultima_execucao") or {}, "ufs": sorted(UFS)}


def a_cert_status(u):
    exige(u, "admin", "fiscal")
    return status_publico()


def a_cert_salvar(u):
    exige(u, "admin")
    b64 = re.sub(r"\s", "", str(B.get("pfx") or ""))
    if not b64 or len(b64) > 60000:
        raise Falha("Envie o arquivo do certificado A1 (.pfx ou .p12, até 40 KB).")
    try:
        pfx = base64.b64decode(b64)
    except Exception:
        raise Falha("Arquivo do certificado inválido.")
    senha = str(B.get("senha") or "")
    chave, cert, extras = abrir_pfx(pfx, senha)
    meta = info_cert(cert)
    if not meta["cnpj"]:
        raise Falha("Não encontrei o CNPJ no certificado. Use um e-CNPJ A1 (ICP-Brasil).")
    if meta["valido_ate"] < hoje().isoformat():
        raise Falha("Este certificado venceu em %s." % data_br(meta["valido_ate"]))
    emps = cfg("empresas") or []
    msg_emp = ""
    if not [x for x in emps if raiz(x.get("cnpj")) == raiz(meta["cnpj"])]:
        emps = emps + [{"cnpj": meta["cnpj"], "nome": meta["titular"], "entidade": meta["titular"], "pais": "Brasil"}]
        cfg_set("empresas", emps, u["op"])
        msg_emp = " O CNPJ %s foi incluído em Empresas." % mascara_doc(meta["cnpj"])
    cfg_set("certificado_cofre", cifrar({"pfx": b64, "senha": senha}), u["op"])
    meta.update({"enviado_por": u["nome"], "enviado_em": agora_txt()})
    antigo = cfg("certificado") or {}
    cfg_set("certificado", meta, u["op"])
    if raiz(antigo.get("cnpj")) != raiz(meta["cnpj"]):
        cfg_set("sefaz_estado", {"nfe": {}, "nfse": {}, "pendentes": [], "log": []}, u["op"])
    o = cfg("sefaz_opcoes") or {}
    for k in ("busca_nfe", "busca_nfse", "ciencia"):
        if k in B:
            o[k] = B.get(k) in (True, "S", "true", 1)
    if str(B.get("uf") or "").upper() in UFS:
        o["uf"] = str(B.get("uf")).upper()
    cfg_set("sefaz_opcoes", o, u["op"])
    ent = cfg("entradas")
    ent.update({"busca_nfe": opcoes()["busca_nfe"], "busca_nfse": opcoes()["busca_nfse"]})
    cfg_set("entradas", ent, u["op"])
    auditar("certificado", meta["cnpj"], "certificado_enviado", u["op"], "validade %s, emissor %s" % (meta["valido_ate"], meta["emissor"]))
    return dict(status_publico(), mensagem="Certificado de %s salvo (válido até %s).%s" % (meta["titular"] or mascara_doc(meta["cnpj"]), data_br(meta["valido_ate"]), msg_emp))


def a_cert_opcoes(u):
    exige(u, "admin")
    o = cfg("sefaz_opcoes") or {}
    for k in ("busca_nfe", "busca_nfse", "ciencia"):
        if k in B:
            o[k] = B.get(k) in (True, "S", "true", 1)
    if str(B.get("uf") or "").upper() in UFS:
        o["uf"] = str(B.get("uf")).upper()
    cfg_set("sefaz_opcoes", o, u["op"])
    ent = cfg("entradas")
    ent.update({"busca_nfe": opcoes()["busca_nfe"], "busca_nfse": opcoes()["busca_nfse"]})
    cfg_set("entradas", ent, u["op"])
    auditar("certificado", "opcoes", "opcoes_sefaz", u["op"], json.dumps(opcoes()))
    return dict(status_publico(), mensagem="Opções da busca automática salvas.")


def a_cert_remover(u):
    exige(u, "admin")
    meta = cfg("certificado") or {}
    cfg_set("certificado_cofre", "", u["op"])
    cfg_set("certificado", {}, u["op"])
    auditar("certificado", meta.get("cnpj") or "", "certificado_removido", u["op"], "")
    return dict(status_publico(), mensagem="Certificado removido. A busca automática fica parada até um novo envio.")


def a_buscar_agora(u):
    exige(u, "admin", "fiscal")
    e, cont = sincronizar("manual: " + u["nome"])
    ue = e.get("ultima_execucao") or {}
    return dict(status_publico(), mensagem="Busca concluída: %d XML(s) recebidos, %d nota(s) nova(s)." % (ue.get("xmls", 0), ue.get("novas", 0)), contagem=cont)


ACOES = {"cert_status": a_cert_status, "cert_salvar": a_cert_salvar, "cert_opcoes": a_cert_opcoes, "cert_remover": a_cert_remover, "buscar_agora": a_buscar_agora}


def principal():
    acao = str(B.get("acao") or "")
    if acao == "cron":
        if not hmac.compare_digest(assinar("cron-sefaz"), str(B.get("chave") or "")):
            raise Falha("Acesso negado.")
        if not (cfg("certificado") or {}).get("cnpj"):
            return resposta_ok(mensagem="Sem certificado; nada a fazer.")
        e, cont = sincronizar("agendamento")
        return resposta_ok(mensagem="ok", ultima_execucao=e.get("ultima_execucao"))
    f = ACOES.get(acao)
    if not f:
        raise Falha("Ação desconhecida.")
    u = usuario_atual()
    return resposta_ok(**f(u))
