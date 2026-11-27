# -*- coding: utf-8 -*-
"""Teste LOCAL (sem rede) das partes do Maestro Certificado e SEFAZ que nao dependem do certificado real:
assinatura XMLDSig do evento de ciencia (confere digest e assinatura RSA-SHA1), leitura da resposta da
Distribuicao DF-e (docZip gzip), filtro de notas emitidas pela propria empresa e o cofre AES-GCM."""
import os, sys, base64, gzip, hashlib, datetime, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import RAIZ
from lxml import etree
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding

src = open(os.path.join(RAIZ, "maestros", "comum.py"), encoding="utf-8").read().replace("__NX_CFG_B64__", base64.b64encode(json.dumps(
    {"tables": {}, "segredo": "s" * 64, "urls": {}}).encode()).decode()) + "\n" + open(os.path.join(RAIZ, "maestros", "certificado.py"), encoding="utf-8").read()
g = {"memoria": {"BEGIN_init": {}}}
exec(compile(src, "certificado", "exec"), g)
falhas = []


def ok(c, m):
    print(("OK   " if c else "FALHA") + " " + m)
    if not c:
        falhas.append(m)


k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "EMPRESA TESTE LTDA:11222333000181")])
agora = datetime.datetime.now(datetime.timezone.utc)
cert = x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(k.public_key()).serial_number(1).not_valid_before(agora).not_valid_after(
    agora + datetime.timedelta(days=365)).sign(k, hashes.SHA256())
meta = g["info_cert"](cert)
ok(meta["cnpj"] == "11222333000181" and meta["titular"] == "EMPRESA TESTE LTDA", "CNPJ e titular extraidos do CN: %s / %s" % (meta["cnpj"], meta["titular"]))


class C:
    chave = k
    der = cert.public_bytes(serialization.Encoding.DER)


ch = "35261011222333000181550010000012341000012345"
inf = ('<infEvento Id="ID210210' + ch + '01"><cOrgao>91</cOrgao><tpAmb>1</tpAmb><CNPJ>11222333000181</CNPJ><chNFe>' + ch + '</chNFe><dhEvento>2026-10-16T04:00:00-03:00</dhEvento>'
       '<tpEvento>210210</tpEvento><nSeqEvento>1</nSeqEvento><verEvento>1.00</verEvento><detEvento versao="1.00"><descEvento>Ciencia da Operacao</descEvento></detEvento></infEvento>')
xml = g["assinar_evento"](C, inf)
ev = etree.fromstring(xml.encode())
ns = {"n": "http://www.portalfiscal.inf.br/nfe", "d": "http://www.w3.org/2000/09/xmldsig#"}
infel = ev.find("n:infEvento", ns)
sig = ev.find("d:Signature", ns)
ok(sig is not None and sig.find("d:SignedInfo/d:Reference", ns).get("URI") == "#ID210210" + ch + "01", "Signature envelopada referencia o Id do evento")
import copy
dig = base64.b64encode(hashlib.sha1(etree.tostring(copy.deepcopy(infel), method="c14n")).digest()).decode()
ok(sig.find("d:SignedInfo/d:Reference/d:DigestValue", ns).text == dig, "DigestValue confere com o C14N do infEvento (verificacao independente)")
si = sig.find("d:SignedInfo", ns)
try:
    cert.public_key().verify(base64.b64decode(sig.find("d:SignatureValue", ns).text), etree.tostring(copy.deepcopy(si), method="c14n"), padding.PKCS1v15(), hashes.SHA1())
    ok(True, "SignatureValue (RSA-SHA1) valida com a chave publica do certificado")
except Exception as e:
    ok(False, "assinatura invalida: %s" % e)
ok("Ciencia da Operacao" in xml, "descEvento sem acento, como o schema exige")
# resposta da distribuicao
res = b'<retDistDFeInt xmlns="http://www.portalfiscal.inf.br/nfe"><chNFe>' + ch.encode() + b'</chNFe><CNPJ>99888777000166</CNPJ><xNome>FORNECEDOR REAL SA</xNome><dhEmi>2026-10-10T10:00:00-03:00</dhEmi><vNF>1234.56</vNF><cSitNFe>1</cSitNFe></retDistDFeInt>'
resumo = res.replace(b"retDistDFeInt", b"resNFe")
proprio = b'<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe><emit><CNPJ>11222333000999</CNPJ></emit><chNFe>x</chNFe></infNFe></NFe></nfeProc>'
terc = b'<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe><emit><CNPJ>99888777000166</CNPJ></emit></infNFe></NFe><protNFe><infProt><chNFe>' + ch.encode() + b'</chNFe></infProt></protNFe></nfeProc>'
e = {"pendentes": [], "nfe": {}, "nfse": {}, "log": []}
saida = []
docs = [{"nsu": "1", "schema": "resNFe_v1.01.xsd", "xml": resumo}, {"nsu": "2", "schema": "procNFe_v4.00.xsd", "xml": proprio}]
g["tratar_docs"](docs, "11222333000181", e, saida, "Busca automática SEFAZ")
ok(len(e["pendentes"]) == 1 and e["pendentes"][0]["valor"] == 1234.56 and not saida, "resumo vira pendente (R$ 1.234,56) e nota emitida pela propria empresa e ignorada")
g["tratar_docs"]([{"nsu": "3", "schema": "procNFe_v4.00.xsd", "xml": terc}], "11222333000181", e, saida, "Busca automática SEFAZ")
ok(len(saida) == 1 and not e["pendentes"], "XML completo do fornecedor vai para o banco e sai da lista de pendentes")
z = base64.b64encode(gzip.compress(resumo)).decode()
soap = ('<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"><soap:Body><nfeDistDFeInteresseResponse xmlns="http://www.portalfiscal.inf.br/nfe/wsdl/NFeDistribuicaoDFe">'
        '<nfeDistDFeInteresseResult><retDistDFeInt xmlns="http://www.portalfiscal.inf.br/nfe" versao="1.01"><tpAmb>1</tpAmb><cStat>138</cStat><xMotivo>Documento localizado</xMotivo>'
        '<ultNSU>000000000000001</ultNSU><maxNSU>000000000000005</maxNSU><loteDistDFeInt><docZip NSU="000000000000001" schema="resNFe_v1.01.xsd">' + z +
        '</docZip></loteDistDFeInt></retDistDFeInt></nfeDistDFeInteresseResult></nfeDistDFeInteresseResponse></soap:Body></soap:Envelope>').encode()


class Resp:
    status_code = 200
    content = soap


class Sess:
    def post(self, *a, **kw):
        self.env = kw.get("data")
        return Resp()


class Cred:
    sessao = Sess()


r = g["dist_dfe"](Cred, "11222333000181", "SP", "<distNSU><ultNSU>000000000000000</ultNSU></distNSU>")
ok(r["cstat"] == "138" and r["max"] == "000000000000005" and len(r["docs"]) == 1 and r["docs"][0]["xml"] == resumo, "resposta da Distribuicao DF-e lida (cStat 138, docZip descompactado)")
env = Cred.sessao.env.decode()
ok("<cUFAutor>35</cUFAutor>" in env and "<CNPJ>11222333000181</CNPJ>" in env and 'versao="1.01"' in env, "envelope SOAP 1.2 com UF, CNPJ e versao 1.01")
c = g["cifrar"]({"pfx": "abc", "senha": "s3nh4"})
ok("s3nh4" not in c and g["decifrar"](c)["senha"] == "s3nh4", "cofre AES-GCM cifra e decifra; senha nao aparece no texto guardado")
print("\n%d falha(s)" % len(falhas))
