# -*- coding: utf-8 -*-
"""Teste completo com BASE FICTICIA, sem tocar no Desk: roda o codigo real dos Maestros no sandbox (Tables em memoria).
Cobre a subida das notas (XML, planilha, PDF lido em camadas), a conferencia so do que ficou em duvida, a classificacao com
2 agentes, o motor de recomendacoes (com evidencias) e o relatorio de insights (redator + revisor + checagem dos numeros).

Uso:  python tools/teste_ficticio.py            (IA simulada, deterministica, com erros planejados)
      python tools/teste_ficticio.py --ia-real  (mesmo roteiro com a IA do Desk; o OCR continua simulado)
Saida: relatorio_teste/ (relatorio_insights.html, insights.json, notas_pdf.json, resultado.txt)"""
import os, sys, json, re, base64, time, datetime, random, html as H
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sandbox import Sandbox, br, uz, sem_acento
from dm import RAIZ

MODO = "real" if "--ia-real" in sys.argv else "mock"
SB = Sandbox(ia=MODO)
EX = os.path.join(RAIZ, "exemplos")
OUT = os.path.join(RAIZ, "relatorio_teste")
os.makedirs(OUT, exist_ok=True)
GAB = json.load(open(os.path.join(EX, "gabarito.json"), encoding="utf-8"))
CLI = GAB["cliente"]
HOJE = datetime.date.today()
random.seed(7)
falhas, linhas_saida = [], []


def log(s=""):
    print(s, flush=True)
    linhas_saida.append(s)


def ok(cond, msg, duro=True):
    """duro=False: no modo IA real so registra (o resultado depende do modelo)."""
    if not cond and (duro or MODO == "mock"):
        falhas.append(msg)
        log("FALHA " + msg)
    else:
        log(("OK    " if cond else "AVISO ") + msg)
    return cond


def rec(corpo):
    r = SB.chamar("recebimento", corpo)
    return r


def api(acao, **k):
    return SB.chamar("api", dict(k, acao=acao))


# ------------------------------------------------------------ utilidades de documento
def dv_cnpj(b12):
    v = [ord(c) - 48 for c in b12]
    for n in (12, 13):
        pesos = list(range(n - 7, 1, -1)) + list(range(9, 1, -1))
        s = sum(a * b for a, b in zip(v, pesos))
        v.append(0 if s % 11 < 2 else 11 - s % 11)
    return b12 + "".join(str(x) for x in v[12:])


def cnpj(seed):
    return dv_cnpj("%08d0001" % seed)


def fmt(c):
    return "%s.%s.%s/%s-%s" % (c[:2], c[2:5], c[5:8], c[8:12], c[12:])


def chave(data, emit, serie, num):
    b = "35%s%s55%03d%09d1%08d" % (data.strftime("%y%m"), emit, serie, num, random.randint(0, 99999999))
    s = sum(int(x) * [2, 3, 4, 5, 6, 7, 8, 9][i % 8] for i, x in enumerate(reversed(b)))
    dv = 11 - s % 11
    return b + str(0 if dv >= 10 else dv)


def mes(k, dia=10):
    d = HOJE.replace(day=1)
    for _ in range(k):
        d = (d - datetime.timedelta(days=1)).replace(day=1)
    return d.replace(day=min(dia, 28))


def dbr(d):
    return d.strftime("%d/%m/%Y")


def xml_nfe(emit, nome, data, itens, num):
    ch = chave(data, emit, 1, num)
    dets, tot = "", 0.0
    for i, (desc, ncm, cfop, un, q, vu) in enumerate(itens):
        vp = round(q * vu, 2)
        tot += vp
        dets += ('<det nItem="%d"><prod><cProd>X%04d</cProd><xProd>%s</xProd><NCM>%s</NCM><CFOP>%s</CFOP><uCom>%s</uCom><qCom>%.4f</qCom><vUnCom>%.4f</vUnCom>'
                 '<vProd>%.2f</vProd></prod><imposto></imposto></det>') % (i + 1, i + 1, desc, ncm, cfop, un, q, vu, vp)
    x = ('<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe Id="NFe%s"><ide><natOp>Venda</natOp><mod>55</mod>'
         '<serie>1</serie><nNF>%d</nNF><dhEmi>%sT10:00:00-03:00</dhEmi><tpNF>1</tpNF></ide><emit><CNPJ>%s</CNPJ><xNome>%s</xNome><enderEmit><UF>SP</UF><cPais>1058</cPais></enderEmit></emit>'
         '<dest><CNPJ>%s</CNPJ><xNome>%s</xNome></dest>%s<total><ICMSTot><vProd>%.2f</vProd><vNF>%.2f</vNF></ICMSTot></total></infNFe></NFe>'
         '<protNFe><infProt><cStat>100</cStat></infProt></protNFe></nfeProc>') % (ch, num, data.isoformat(), emit, nome, CLI["cnpj"], CLI["nome"], dets, tot, tot)
    return x


def xml_nfse(prest, nome, data, desc, cod, valor, num):
    idn = "NFS3550308%s%013d%013d" % ("2", int(prest[:13]), num)
    return ('<?xml version="1.0" encoding="UTF-8"?><NFSe xmlns="http://www.sped.fazenda.gov.br/nfse"><infNFSe Id="%s"><xLocEmi>Sao Paulo</xLocEmi><nNFSe>%d</nNFSe>'
            '<cStat>100</cStat><emit><CNPJ>%s</CNPJ><xNome>%s</xNome></emit><DPS><infDPS><dhEmi>%sT09:00:00-03:00</dhEmi><serie>1</serie><prest><CNPJ>%s</CNPJ></prest>'
            '<toma><CNPJ>%s</CNPJ><xNome>%s</xNome></toma><serv><cServ><cTribNac>%s</cTribNac><xDescServ>%s</xDescServ></cServ></serv>'
            '<valores><vServPrest><vServ>%.2f</vServ></vServPrest></valores></infDPS></DPS></infNFSe></NFSe>') % (
        idn[:53], num, prest, nome, data.isoformat(), prest, CLI["cnpj"], CLI["nome"], cod, desc, valor)


def danfe_txt(d, total_borrado=False, data_quebrada=False, cnpj_impresso=None, chave_impressa=None):
    ch = chave_impressa or d["chave"]
    prod = round(sum(i[4] * i[5] for i in d["itens"]), 2)
    tot = round(prod + d.get("frete", 0) - d.get("desconto", 0) + d.get("ipi", 0), 2)
    tt = "##.###,##" if total_borrado else br(tot)
    data = d["data"]
    linhas = ["DANFE", "DOCUMENTO AUXILIAR DA NOTA FISCAL ELETRÔNICA", "0 - ENTRADA   1 - SAÍDA    1",
              "Nº %03d.%03d.%03d    SÉRIE 1    FOLHA 1/1" % (d["numero"] // 1000000, (d["numero"] // 1000) % 1000, d["numero"] % 1000),
              "CHAVE DE ACESSO", " ".join(ch[i:i + 4] for i in range(0, 44, 4)),
              "Consulta de autenticidade no portal nacional da NF-e www.nfe.fazenda.gov.br/portal ou no site da Sefaz Autorizadora",
              "EMITENTE", d["emit_nome"].upper(), "Rua das Industrias, 100 - Distrito Industrial - Sao Paulo - SP - CEP 04000-000",
              "CNPJ %s    INSCRIÇÃO ESTADUAL 112.233.445.110" % fmt(cnpj_impresso or d["emit"]),
              "NATUREZA DA OPERAÇÃO: VENDA DE MERCADORIA ADQUIRIDA DE TERCEIROS", "DESTINATÁRIO / REMETENTE",
              "NOME / RAZÃO SOCIAL: %s    CNPJ / CPF: %s" % (CLI["nome"].upper(), fmt(CLI["cnpj"]))]
    if data_quebrada:
        linhas += ["DATA DA EMISSÃO", dbr(data), "DATA DA SAÍDA/ENTRADA", dbr(data)]
    else:
        linhas += ["DATA DA EMISSÃO: %s    DATA DA SAÍDA/ENTRADA: %s" % (dbr(data), dbr(data))]
    linhas += ["FATURA / DUPLICATA   NÚMERO 001   VENCIMENTO: %s   VALOR: %s" % (dbr(data + datetime.timedelta(days=30)), tt),
               "CÁLCULO DO IMPOSTO", "BASE DE CÁLCULO DO ICMS 0,00   VALOR DO ICMS 0,00   VALOR TOTAL DOS PRODUTOS %s" % br(prod),
               "VALOR DO FRETE %s   VALOR DO SEGURO 0,00   DESCONTO %s   OUTRAS DESPESAS ACESSÓRIAS 0,00   VALOR DO IPI %s   VALOR TOTAL DA NOTA %s" % (
                   br(d.get("frete", 0)), br(d.get("desconto", 0)), br(d.get("ipi", 0)), tt),
               "DADOS DOS PRODUTOS / SERVIÇOS", "CÓDIGO   DESCRIÇÃO DO PRODUTO   NCM/SH   CFOP   UN   QUANT.   V. UNITÁRIO   V. TOTAL"]
    for k, (desc, ncm, cfop, un, q, vu) in enumerate(d["itens"]):
        linhas.append("P%04d   %s   %s   %s   %s   %s   %s   %s" % (k + 1, desc, ncm, cfop, un, br(q, 4), br(vu, 4), br(q * vu)))
    linhas += ["DADOS ADICIONAIS", "Pedido de compra 4500012345. Documento emitido por sistema proprio."]
    return "\n".join(linhas), tot, prod


def verdade_danfe(d, tot, prod):
    return {"tipo": "NF-e", "chave_acesso": d["chave"], "numero": str(d["numero"]), "serie": "1", "data_emissao": d["data"].isoformat(), "emitente_doc": d["emit"],
            "emitente_nome": d["emit_nome"], "destinatario_doc": CLI["cnpj"], "destinatario_nome": CLI["nome"], "moeda": "BRL", "pais_emitente": "Brasil",
            "valor_total": tot, "valor_produtos": prod, "frete": d.get("frete", 0), "seguro": 0, "desconto": d.get("desconto", 0), "outras_despesas": 0,
            "ipi": d.get("ipi", 0), "icms_st": 0,
            "itens": [{"descricao": i[0], "codigo": "P%04d" % (k + 1), "ncm": i[1], "cfop": i[2], "quantidade": i[4], "unidade": i[3], "valor_unitario": i[5],
                       "valor_total": round(i[4] * i[5], 2)} for k, i in enumerate(d["itens"])]}


def nfse_txt(p, cnpj_impresso=None):
    return "\n".join(["PREFEITURA DO MUNICÍPIO DE SÃO PAULO", "SECRETARIA MUNICIPAL DA FAZENDA", "NOTA FISCAL DE SERVIÇOS ELETRÔNICA - NFS-e",
                      "Número da Nota: %08d" % p["numero"], "Data e Hora de Emissão: %s 10:22:11" % dbr(p["data"]), "Código de Verificação: AB12-CD34",
                      "PRESTADOR DE SERVIÇOS", "CPF/CNPJ: %s    Inscrição Municipal: 1.234.567-8" % fmt(cnpj_impresso or p["emit"]),
                      "Nome/Razão Social: %s" % p["emit_nome"].upper(), "Endereço: Av. Paulista, 1000 - Bela Vista - São Paulo - SP",
                      "TOMADOR DE SERVIÇOS", "Nome/Razão Social: %s" % CLI["nome"].upper(), "CPF/CNPJ: %s" % fmt(CLI["cnpj"]),
                      "DISCRIMINAÇÃO DOS SERVIÇOS", p["desc"], "VALOR TOTAL DO SERVIÇO = R$ %s" % br(p["valor"]),
                      "Código do Serviço: %s - %s" % (p["cod"], p["cod_txt"]),
                      "Valor Total das Deduções (R$) 0,00   Base de Cálculo (R$) %s   Alíquota (%%) 2,00%%   Valor do ISS (R$) %s" % (br(p["valor"]), br(p["valor"] * 0.02))])


def verdade_nfse(p, doc_lido=None):
    return {"tipo": "NFS-e", "chave_acesso": None, "numero": str(p["numero"]), "serie": None, "data_emissao": p["data"].isoformat(), "emitente_doc": doc_lido or p["emit"],
            "emitente_nome": p["emit_nome"], "destinatario_doc": CLI["cnpj"], "destinatario_nome": CLI["nome"], "moeda": "BRL", "pais_emitente": "Brasil",
            "valor_total": p["valor"], "valor_produtos": 0, "frete": 0, "seguro": 0, "desconto": 0, "outras_despesas": 0, "ipi": 0, "icms_st": 0,
            "itens": [{"descricao": p["desc"], "servico": p["cod"], "quantidade": 1, "unidade": "SV", "valor_unitario": p["valor"], "valor_total": p["valor"]}]}


def enviar_pdf(nome, texto):
    b64 = base64.b64encode(("%PDF-sandbox " + nome).encode()).decode()
    SB.ocr_textos[b64] = texto
    return rec({"acao": "enviar", "formato": "pdf", "nome": nome, "conteudo": b64})


def nota_por_k(k):
    return api("nota", k=k)


# =================================================================== 0) ambiente
t_ini = time.time()
log("== Sandbox NexoSpend NF · IA %s · %s" % ("REAL (Desk)" if MODO == "real" else "simulada", datetime.datetime.now().strftime("%d/%m/%Y %H:%M")))
SB.carregar_categorias()
SB.config("empresas", [{"cnpj": CLI["cnpj"], "nome": CLI["nome"], "pais": "Brasil"}])

# =================================================================== 1) base XML/planilha (74 casos com gabarito)
log("\n== 1) Subida da base ficticia: XML de NF-e/NFS-e, eventos e planilha")
fim = [g for g in GAB["notas"] if g["arquivo"].startswith(("evento", "duplicada"))]
ordem = [g for g in GAB["notas"] if g not in fim] + fim
acertos, total_casos, chaves_arq = 0, 0, {}
for g in ordem:
    arq, esp = g["arquivo"], g["esperado"]
    if arq.endswith(".json"):
        rs = [rec({"acao": "enviar", "formato": "registro", "nome": arq, "registro": reg}) for reg in json.load(open(os.path.join(EX, arq), encoding="utf-8"))]
        bom = all(r.get("ok") == "S" and (r.get("nota") or {}).get("status") == "no_gasto" for r in rs)
        total_casos += 1
        acertos += bom
        if not bom:
            log("   x %s: %s" % (arq, [((r.get("nota") or {}).get("status"), r.get("erro")) for r in rs]))
        continue
    b = open(os.path.join(EX, arq), "rb").read()
    r = rec({"acao": "enviar", "formato": "xml", "nome": arq, "conteudo": base64.b64encode(b).decode()})
    st = (r.get("nota") or {}).get("status")
    chaves_arq[arq] = (r.get("nota") or {}).get("chave_unica")
    alvo = esp.split()[0]
    bom = {"no_gasto": st == "no_gasto", "cancelada": st in ("cancelada", "no_gasto") if "depois" in esp else st == "cancelada", "fora": st == "fora",
           "problema": st == "problema", "revisao": st == "revisao", "ja_existia": r.get("resultado") == "ja_existia", "nao_e_nota": r.get("resultado") == "nao_e_nota",
           "cancelamento": r.get("resultado") == "cancelamento"}.get(alvo, False)
    total_casos += 1
    acertos += bool(bom)
    if not bom:
        log("   x %-28s esperado %-26s veio %s / %s %s" % (arq, esp, r.get("resultado"), st, r.get("erro") or ""))
ok(acertos == total_casos, "base XML/planilha: %d de %d casos com o resultado do gabarito" % (acertos, total_casos))
notas = SB.linhas("notas")
canc = [n for n in notas if n["chave_unica"] == chaves_arq.get([g["arquivo"] for g in GAB["notas"] if "evento depois" in g["esperado"]][0])]
ok(bool(canc) and canc[0]["status"] == "cancelada", "nota cancelada por evento posterior saiu do gasto")

# =================================================================== 2) classificacao com 2 agentes
log("\n== 2) Classificacao: itens sem sinal fiscal vao para 2 agentes independentes")
F2 = {"tec": (cnpj(70809011), "Climatec Refrigeracao Ltda"), "mkt": (cnpj(70809021), "Promo Brindes Ltda"), "sw": (cnpj(70809031), "CadSoft Licencas Ltda"),
      "epi": (cnpj(70809041), "Protege EPI Ltda"), "net": (cnpj(70809051), "Rede Forte Distribuidora Ltda"), "trn": (cnpj(70809061), "Escola Altura Treinamentos Ltda")}
extras = [("xml_nfse", F2["tec"], mes(1, 7), "Instalacao e manutencao de ar-condicionado split 24000 BTUs", "", 3800.0),
          ("xml_nfe", F2["mkt"], mes(1, 9), [("KIT BOAS VINDAS PERSONALIZADO", "63079090", "5102", "UN", 50, 89.9)]),
          ("xml_nfe", F2["sw"], mes(2, 3), [("LICENCA ANUAL SOFTWARE CAD 3D", "", "5933", "UN", 2, 6400.0)]),
          ("xml_nfe", F2["epi"], mes(2, 11), [("LUVA NITRILICA DESCARTAVEL CX 100", "40151900", "5102", "CX", 40, 32.5)]),
          ("xml_nfe", F2["net"], mes(1, 15), [("CABO DE REDE CAT6 CAIXA 305M", "85444900", "5102", "CX", 6, 780.0)]),
          ("xml_nfse", F2["trn"], mes(3, 4), "Treinamento NR-35 trabalho em altura - turma de 20 pessoas", "", 5200.0)]
res_cls = []
for k, e in enumerate(extras):
    if e[0] == "xml_nfe":
        x = xml_nfe(e[1][0], e[1][1], e[2], e[3], 7000 + k)
    else:
        x = xml_nfse(e[1][0], e[1][1], e[2], e[3], e[4], e[5], 7000 + k)
    r = rec({"acao": "enviar", "formato": "xml", "nome": "extra_%d.xml" % k, "conteudo": base64.b64encode(x.encode()).decode()})
    res_cls.append(r)
ag_itens = []
for n in SB.linhas("notas"):
    for it in (uz(n["dados_json"]) or {}).get("itens") or []:
        if it.get("agentes"):
            ag_itens.append(it)
lim = 80
rev2 = sum(1 for i in ag_itens if i.get("revisar"))
rev1 = sum(1 for i in ag_itens if (i["agentes"].get("a") or [0, 0, 0])[2] < lim or not i["agentes"].get("a"))
errado1 = [i["descricao"] for i in ag_itens if i["agentes"].get("a") and i["agentes"]["a"][2] >= lim and i["agentes"].get("b") and i["agentes"]["a"][1] != i["agentes"]["b"][1]]
for i in ag_itens:
    a, b = i["agentes"].get("a"), i["agentes"].get("b")
    log("   %-52s A: %-28s B: %-28s -> %s (%s)" % (i["descricao"][:52], ("%s %d" % (a[1], a[2])) if a else "-", ("%s %d" % (b[1], b[2])) if b else "-",
                                                 i.get("subcategoria"), "revisao" if i.get("revisar") else "automatico"))
ok(len(ag_itens) >= 6, "%d itens sem sinal fiscal passaram pelos 2 agentes" % len(ag_itens))
ok(rev2 <= rev1, "fila de revisao com 2 agentes: %d item(ns); com 1 agente seriam %d" % (rev2, rev1), duro=False)
ok(not [i for i in ag_itens if i["descricao"] in errado1 and not i.get("revisar")],
   "divergencia entre agentes vai para revisao (com 1 agente entraria errado: %s)" % (", ".join(x[:30] for x in errado1) or "nenhum"), duro=False)

# =================================================================== 3) PDFs lidos em camadas
log("\n== 3) PDF: regras + leitor A + leitor B + arbitro + checagens cruzadas")
FP = {"vale": (cnpj(40506070), "Plasticos Vale Embalagens Ltda"), "tech": (cnpj(30405060), "TechParts Informatica Ltda"),
      "pack": (cnpj(11222333), "Contract Packaging Embalagens Ltda"), "sun": (cnpj(60708090), "Project Sunrise Consultoria Ltda"),
      "lab": (cnpj(65708090), "LabMetro Calibracao Ltda"), "fer": (cnpj(66708090), "Ferramentaria Alfa Ltda")}
cenarios = []


def danfe_doc(key, data, num, itens, **k):
    e = FP[key]
    d = {"emit": e[0], "emit_nome": e[1], "data": data, "numero": num, "itens": itens}
    d.update(dict((x, k[x]) for x in ("frete", "desconto", "ipi") if x in k))
    d["chave"] = chave(data, e[0], 1, num)
    return d


# P1 limpa com frete e desconto
d = danfe_doc("vale", mes(1, 6), 4501, [("BOBINA PLASTICA POLIETILENO 30 MICRAS", "39201010", "5102", "KG", 500, 12.0), ("FILME STRETCH 500 MM 25 MICRAS", "39201099", "5102", "RL", 100, 40.0)],
              frete=150.0, desconto=50.0)
t, tot, prod = danfe_txt(d)
SB.registrar_doc("CHAVE DE ACESSO\n" + " ".join(d["chave"][i:i + 4] for i in range(0, 44, 4)), verdade_danfe(d, tot, prod))
cenarios.append(("P1 DANFE limpo com frete e desconto (itens nao somam o total sem rateio)", "pdf_p1.pdf", t, {"status": "no_gasto"}))
# P2 leitor A erra o total
d = danfe_doc("tech", mes(2, 12), 4502, [("MONITOR LED 24 POL FULL HD", "85285220", "5102", "UN", 10, 1244.5)])
t, tot, prod = danfe_txt(d)
SB.registrar_doc(" ".join(d["chave"][i:i + 4] for i in range(0, 44, 4)), verdade_danfe(d, tot, prod), {"a": {"valor_total": round(tot / 10, 2)}})
cenarios.append(("P2 leitor A leu o total errado (1 casa a menos)", "pdf_p2.pdf", t, {"status": "no_gasto", "corrigido": "valor_total"}))
# P3 leitor B troca emitente e destinatario
d = danfe_doc("pack", mes(3, 5), 4503, [("CAIXA PAPELAO ONDULADO 40X30X20 CM", "48191000", "5102", "UN", 1500, 4.15)])
t, tot, prod = danfe_txt(d)
v = verdade_danfe(d, tot, prod)
SB.registrar_doc(" ".join(d["chave"][i:i + 4] for i in range(0, 44, 4)), v, {"b": {"emitente_doc": CLI["cnpj"], "destinatario_doc": d["emit"]}})
cenarios.append(("P3 leitor B trocou emitente e destinatario", "pdf_p3.pdf", t, {"status": "no_gasto", "corrigido": "emitente_doc"}))
# P4 NFS-e limpa
p = {"emit": FP["sun"][0], "emit_nome": FP["sun"][1], "data": mes(0, 3), "numero": 1289, "valor": 7400.0, "desc": "Consultoria em gestao - Project Sunrise - horas do mes",
     "cod": "17.01", "cod_txt": "Assessoria ou consultoria de qualquer natureza"}
SB.registrar_doc("Número da Nota: %08d" % p["numero"], verdade_nfse(p))
cenarios.append(("P4 NFS-e de servico limpa", "pdf_p4.pdf", nfse_txt(p), {"status": "no_gasto"}))
# P5 OCR estragou 1 digito do CNPJ do prestador
p5 = {"emit": FP["lab"][0], "emit_nome": FP["lab"][1], "data": mes(1, 21), "numero": 3310, "valor": 2950.0, "desc": "Calibracao de paquimetros e micrometros com certificado RBC",
      "cod": "14.06", "cod_txt": "Instalacao e montagem de aparelhos"}
ruim = p5["emit"][:9] + str((int(p5["emit"][9]) + 3) % 10) + p5["emit"][10:]
SB.registrar_doc("Número da Nota: %08d" % p5["numero"], verdade_nfse(p5, doc_lido=ruim))
cenarios.append(("P5 OCR trocou 1 digito do CNPJ do prestador (DV invalido)", "pdf_p5.pdf", nfse_txt(p5, cnpj_impresso=ruim), {"status": "conferencia", "duvidas": ["emitente_doc"]}))
# P6 total borrado
d6 = danfe_doc("fer", mes(2, 18), 4506, [("BROCA METAL DURO 8 MM", "82075011", "5102", "UN", 40, 55.0), ("FRESA TOPO 12 MM", "82077010", "5102", "UN", 10, 100.0)], ipi=160.0)
t, tot6, prod = danfe_txt(d6, total_borrado=True)
v = verdade_danfe(d6, tot6, prod)
SB.registrar_doc(" ".join(d6["chave"][i:i + 4] for i in range(0, 44, 4)), v, {"a": {"valor_total": None}, "b": {"valor_total": None}})
cenarios.append(("P6 total da nota ilegivel no PDF", "pdf_p6.pdf", t, {"status": "conferencia", "duvidas": ["valor_total"]}))
# P7 invoice em USD
t7 = "\n".join(["GLOBAL MOLDS INC", "1200 Industrial Pkwy, Dayton, OH 45402, United States", "COMMERCIAL INVOICE", "Invoice No. GM-2026-118",
                "Invoice date: %s" % mes(1, 14).isoformat(), "Bill to: %s - CNPJ %s" % (CLI["nome"].upper(), fmt(CLI["cnpj"])), "Description    Qty    Unit price    Amount",
                "Injection mold maintenance service - preventive    1    US$ 3,250.00    US$ 3,250.00", "TOTAL DUE: US$ 3,250.00", "Payment terms: 30 days"])
SB.registrar_doc("GM-2026-118", {"tipo": "Invoice", "numero": "GM-2026-118", "data_emissao": mes(1, 14).isoformat(), "emitente_doc": None, "emitente_nome": "Global Molds Inc",
                                 "destinatario_doc": CLI["cnpj"], "destinatario_nome": CLI["nome"], "moeda": "USD", "pais_emitente": "Estados Unidos", "valor_total": 3250.0,
                                 "itens": [{"descricao": "Injection mold maintenance service - preventive", "servico": "14.01", "quantidade": 1, "unidade": "SV",
                                            "valor_unitario": 3250.0, "valor_total": 3250.0}]})
cenarios.append(("P7 invoice estrangeira em US$", "pdf_p7.pdf", t7, {"status": "no_gasto"}))
# P8 nao e nota
cenarios.append(("P8 proposta comercial (nao e nota)", "pdf_p8.pdf", "PROPOSTA COMERCIAL 55/2026\nValidade: 30 dias\nItem: servico de pintura predial\nPreco: R$ 18.000,00", {"resultado": "nao_e_nota"}))
# P9 PDF de uma NF-e que ja entrou por XML
root = ET.fromstring(open(os.path.join(EX, "nfe_1001.xml"), "rb").read())
ns = {"n": "http://www.portalfiscal.inf.br/nfe"}
g = lambda p_: root.find(p_, ns).text
d9 = {"emit": g(".//n:emit/n:CNPJ"), "emit_nome": g(".//n:emit/n:xNome"), "data": datetime.date.fromisoformat(g(".//n:ide/n:dhEmi")[:10]), "numero": int(g(".//n:ide/n:nNF")),
      "chave": root.find(".//n:infNFe", ns).get("Id")[3:],
      "itens": [(det.find("n:prod/n:xProd", ns).text, det.find("n:prod/n:NCM", ns).text, det.find("n:prod/n:CFOP", ns).text, det.find("n:prod/n:uCom", ns).text,
                 float(det.find("n:prod/n:qCom", ns).text), float(det.find("n:prod/n:vUnCom", ns).text)) for det in root.findall(".//n:det", ns)]}
t, tot, prod = danfe_txt(d9)
SB.registrar_doc(" ".join(d9["chave"][i:i + 4] for i in range(0, 44, 4)), verdade_danfe(d9, tot, prod))
cenarios.append(("P9 PDF de nota que ja entrou por XML (nao pode duplicar)", "pdf_p9.pdf", t, {"resultado": "ja_existia"}))
# P10 leitor A pegou o vencimento como data de emissao
d = danfe_doc("tech", mes(4, 8), 4510, [("TECLADO E MOUSE SEM FIO KIT", "84716052", "5102", "UN", 30, 145.0)])
t, tot, prod = danfe_txt(d, data_quebrada=True)
SB.registrar_doc(" ".join(d["chave"][i:i + 4] for i in range(0, 44, 4)), verdade_danfe(d, tot, prod), {"a": {"data_emissao": (d["data"] + datetime.timedelta(days=30)).isoformat()}})
cenarios.append(("P10 leitor A leu o vencimento como emissao (arbitro decide)", "pdf_p10.pdf", t, {"status": "no_gasto", "arbitrado": "data"}))
# P11 OCR trocou 0 por O na chave impressa
d = danfe_doc("vale", mes(5, 9), 4511, [("RESINA PP INJECAO", "39021020", "5102", "KG", 800, 9.6)])
ch_ocr = d["chave"][:6] + d["chave"][6:10].replace("0", "O") + d["chave"][10:]
t, tot, prod = danfe_txt(d, chave_impressa=ch_ocr)
SB.registrar_doc(" ".join(ch_ocr[i:i + 4] for i in range(0, 44, 4)), verdade_danfe(d, tot, prod))
cenarios.append(("P11 OCR trocou 0 por O na chave de acesso", "pdf_p11.pdf", t, {"status": "no_gasto"}))
# P12 a IA nao respondeu
p12 = {"emit": FP["lab"][0], "emit_nome": FP["lab"][1], "data": mes(2, 2), "numero": 3290, "valor": 1800.0, "desc": "Ensaio de dureza Rockwell em 12 amostras", "cod": "14.06", "cod_txt": "x"}
SB.registrar_doc("Número da Nota: %08d" % p12["numero"], verdade_nfse(p12), {"a": "FALHA", "b": "FALHA"})
cenarios.append(("P12 os dois leitores de IA falharam" if MODO == "mock" else "P12 NFS-e simples (falha de IA so e simulada no modo mock)", "pdf_p12.pdf", nfse_txt(p12),
                 {"status": ("conferencia", "problema")} if MODO == "mock" else {"status": "no_gasto"}))

res_pdf = {}
for nome_c, arq, texto, esp in cenarios:
    t0 = time.time()
    r = enviar_pdf(arq, texto)
    nt = r.get("nota") or {}
    lp = {}
    if nt.get("_k"):
        lp = (nota_por_k(nt["_k"]).get("leitura_pdf") or {})
    cs = lp.get("campos") or {}
    st = nt.get("status")
    res_pdf[arq] = {"cenario": nome_c, "resultado": r.get("resultado"), "status": st, "motivo": nt.get("motivo"), "k": nt.get("_k"), "chave_unica": nt.get("chave_unica"),
                    "duvidas": lp.get("duvidas"), "confianca": lp.get("confianca"), "camadas": lp.get("camadas"), "checagens": lp.get("checagens"),
                    "campos": dict((c, {"valor": x.get("valor"), "status": x.get("status"), "nota": x.get("nota")}) for c, x in cs.items()), "s": round(time.time() - t0, 1)}
    log("   %-62s -> %-12s %-12s conf.%s duvidas=%s (%.1fs)" % (nome_c[:62], r.get("resultado"), st, lp.get("confianca"), ",".join(lp.get("duvidas") or []) or "-", time.time() - t0))
    if "resultado" in esp:
        ok(r.get("resultado") == esp["resultado"], "%s: resultado %s" % (arq, r.get("resultado")))
        continue
    alvo = esp["status"] if isinstance(esp["status"], tuple) else (esp["status"],)
    ok(st in alvo, "%s: status %s (esperado %s)" % (arq, st, "/".join(alvo)), duro=arq in ("pdf_p5.pdf", "pdf_p6.pdf", "pdf_p8.pdf", "pdf_p9.pdf", "pdf_p12.pdf") or MODO == "mock")
    if esp.get("duvidas"):
        ok(lp.get("duvidas") == esp["duvidas"], "%s: conferencia pede SO %s (pediu %s)" % (arq, esp["duvidas"], lp.get("duvidas")))
    if esp.get("corrigido"):
        ok(cs.get(esp["corrigido"], {}).get("status") == "corrigido", "%s: camada de consenso corrigiu %s (%s)" % (arq, esp["corrigido"], cs.get(esp["corrigido"], {}).get("nota")), duro=False)
    if esp.get("arbitrado"):
        ok(cs.get(esp["arbitrado"], {}).get("status") in ("arbitrado", "confirmado"), "%s: %s resolvido (%s)" % (arq, esp["arbitrado"], cs.get(esp["arbitrado"], {}).get("nota")), duro=False)
auto = [a for a, x in res_pdf.items() if x["status"] == "no_gasto"]
pend = [a for a, x in res_pdf.items() if x["status"] == "conferencia"]
log("   PDFs que entraram sozinhos: %d · pedindo conferencia: %d (antes, qualquer divergencia mandava a nota inteira para digitar)" % (len(auto), len(pend)))

log("\n== 3b) Conferencia so dos campos em duvida")
x5 = res_pdf["pdf_p5.pdf"]
if x5.get("k") and x5["status"] == "conferencia":
    r = rec({"acao": "conferir", "chave_unica": x5["chave_unica"], "campos": {"emitente_doc": p5["emit"]}})
    ok((r.get("nota") or {}).get("status") == "no_gasto", "P5: pessoa corrigiu so o CNPJ -> nota no gasto (%s)" % ((r.get("nota") or {}).get("status") or r.get("erro")))
x6 = res_pdf["pdf_p6.pdf"]
if x6.get("k") and x6["status"] == "conferencia":
    r = rec({"acao": "conferir", "chave_unica": x6["chave_unica"], "campos": {"valor_total": str(tot6)}})
    st6 = (r.get("nota") or {}).get("status")
    ok(st6 == "no_gasto", "P6: pessoa informou so o total -> nota no gasto (%s)" % (st6 or r.get("erro")))
    n6 = nota_por_k(x6["k"])
    soma6 = round(sum(i["valor"] for i in n6.get("itens") or []), 2)
    ok(abs(soma6 - tot6) < 0.02, "P6: IPI rateado nos itens: soma dos itens %s = total %s" % (br(soma6), br(tot6)))
dup = [n for n in SB.linhas("notas") if n["chave_unica"] == d9["chave"]]
ok(len(dup) == 1, "P9: a NF-e continua 1 nota so (XML + PDF), sem gasto duplicado")
json.dump(res_pdf, open(os.path.join(OUT, "notas_pdf.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# =================================================================== 4) motor
log("\n== 4) Motor de recomendacoes")
r = SB.chamar("motor", {"acao": "recalcular", "forcar": "S"})
ok(r.get("ok") == "S", "recalculo: %s" % (r.get("mensagem") or r.get("erro")))
recs = [x for x in SB.linhas("recomendacoes") if x["ativa"] != "N"]
tipos = sorted(set(x["tipo"] for x in recs))
ok(set(tipos) >= {"contrato", "tail", "formalizar", "consolidar", "preco", "volume"}, "tipos de oportunidade encontrados: %s" % ", ".join(tipos), duro=False)
sem_ev = []
for x in recs:
    fj = uz(x["fatores_json"]) or {}
    nj = uz(x["notas_json"]) or {}
    soma = sum(v for _, v in nj.get("linhas") or [])
    if abs(soma - float(fj.get("end_disp") or 0)) > 1:
        falhas.append("rec %s: soma das notas %.2f != enderecavel %.2f" % (x["titulo"], soma, float(fj.get("end_disp") or 0)))
    if len(fj.get("evidencias") or []) < 3 or len(fj.get("passos") or []) < 2:
        sem_ev.append(x["titulo"])
ok(not sem_ev, "toda recomendacao tem evidencias (3+) e proximos passos (2+)%s" % (": faltou em " + ", ".join(sem_ev) if sem_ev else ""))
log("   todas as %d recomendacoes: gasto enderecavel = soma das notas que sustentam o numero" % len(recs))
for x in sorted(recs, key=lambda x: -int(x["score"]))[:4]:
    fj = uz(x["fatores_json"]) or {}
    log("   [%s] %s · score %s · %s" % (x["prioridade"], x["titulo"], x["score"], fj.get("periodo")))
    for e in (fj.get("evidencias") or [])[:3]:
        log("        - " + e)

# =================================================================== 5) painel e insights
log("\n== 5) Painel e relatorio de insights")
p = api("painel", periodo={"meses": 12})
soma_cat = sum(c["valor"] for c in p.get("categorias") or [])
ok(p.get("ok") == "S" and abs(soma_cat - p["kpis"]["gasto"]) < 1, "painel: soma das categorias (%s) = gasto total (%s)" % (br(soma_cat), br(p["kpis"]["gasto"])))
ins = api("insights", periodo={"meses": 12}, forcar="S")
ok(ins.get("ok") == "S", "relatorio de insights gerado (%s)" % (ins.get("erro") or "%d insights, %d oportunidades" % (len(ins.get("insights") or []), len(ins.get("oportunidades") or []))))
if ins.get("ok") == "S":
    ok(abs(ins["kpis"]["gasto"] - p["kpis"]["gasto"]) < 1, "insights e painel mostram o mesmo gasto (%s)" % ins["kpis"]["gasto_txt"])
    tx = ins["texto"]
    log("   camadas: " + " | ".join("%s: %s" % (c["nome"], c["det"]) for c in tx["camadas"]))
    ok(tx["fonte"] == "ia" or MODO == "real", "texto final escrito pela IA e aprovado nas checagens (fonte=%s)" % tx["fonte"], duro=False)
    secs = set(i["sec"] for i in ins["insights"])
    ok(len(secs) >= 6, "insights cobrem %d frentes: %s" % (len(secs), ", ".join(sorted(secs))))
    ok(all(o["evidencias"] for o in ins["oportunidades"]), "cada oportunidade do relatorio traz evidencias das notas")
    SB.alucinar = True
    ins2 = api("insights", periodo={"meses": 12}, forcar="S")
    SB.alucinar = False
    t2 = json.dumps(dict((k_, (ins2.get("texto") or {}).get(k_)) for k_ in ("resumo", "destaques", "prioridades")), ensure_ascii=False)
    ok("987.654" not in t2, "redator inventou 'R$ 987.654': o numero NAO chegou ao relatorio (%s)" % " | ".join(
        "%s: %s" % (c["nome"], c["det"]) for c in (ins2.get("texto") or {}).get("camadas") or [] if c["nome"] != "Calculo pelas notas"))
    json.dump(ins, open(os.path.join(OUT, "insights.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log("\n   RESUMO EXECUTIVO: " + tx["resumo"])
    for dd in tx["destaques"]:
        log("   - " + dd)
    log("   Prioridades:")
    for i, pp in enumerate(tx["prioridades"], 1):
        log("   %d. %s" % (i, pp))
    # relatorio HTML para abrir no navegador (mesmo conteudo do botao Baixar relatorio da tela)
    e = H.escape
    li = lambda a: "".join("<li>%s</li>" % e(str(x)) for x in a or [])
    k = ins["kpis"]
    pg = ['<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Relatorio de insights (base ficticia)</title><style>body{font-family:Arial,sans-serif;color:#060E28;max-width:920px;margin:30px auto;padding:0 20px;line-height:1.5}'
          'h2{font-size:16px;margin-top:26px;border-bottom:2px solid #0237FF;padding-bottom:4px}.k{display:inline-block;margin:6px 18px 6px 0}.k b{display:block;font-size:18px}.k span{font-size:11px;color:#4A5565}'
          '.i{border:1px solid #ddd;border-radius:10px;padding:10px 14px;margin:8px 0}.i small{color:#4A5565}.alto{border-left:4px solid #0237FF}.mut{color:#4A5565;font-size:12px}'
          'table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #eee;padding:6px;text-align:left;font-size:13px}</style></head><body>',
          "<h1>Nexo Spend NF · Relatorio de insights</h1><div class='mut'>BASE FICTICIA · %s · IA %s · gerado em %s</div>" % (e(ins["periodo"]), MODO, e(ins["gerado_em"])),
          "<h2>Resumo executivo</h2><p>%s</p><h3>Destaques</h3><ul>%s</ul><h3>Prioridades</h3><ol>%s</ol>" % (e(tx["resumo"]), li(tx["destaques"]), li(tx["prioridades"])),
          "<div class='mut'>Validacao: %s</div>" % e(" · ".join("%s (%s)" % (c["nome"], c["det"]) for c in tx["camadas"])),
          "<h2>Numeros</h2>" + "".join("<div class='k'><b>%s</b><span>%s</span></div>" % (e(str(v)), e(r_)) for r_, v in (
              ("Gasto", k["gasto_txt"]), ("Contra o periodo anterior", k.get("variacao_txt") or "-"), ("Notas", k["notas"]), ("Fornecedores", k["fornecedores"]),
              ("Oportunidade mapeada", k.get("oportunidade_txt")), ("Economia estimada", k.get("economia_txt")))),
          "<h2>Insights</h2>" + "".join("<div class='i %s'><small>%s · %s</small><div><b>%s</b></div><div>%s</div></div>" % (i["impacto"], i["impacto"], i["sec"], e(i["titulo"]), e(i["texto"])) for i in ins["insights"]),
          "<h2>Oportunidades</h2>" + "".join("<div class='i alto'><small>%s · score %s/100</small><div><b>%s</b></div><div>%s</div><div>Enderecavel %s · economia %s</div><ul>%s</ul><div class='mut'>Riscos: %s</div><div class='mut'>Passos: %s</div></div>" % (
              e(o["tipo"]), o["score"], e(o["titulo"]), e(o["acao"]), e(o["enderecavel_txt"]), e(o["economia_txt"]), li(o["evidencias"]), e("; ".join(o["riscos"])), e(" -> ".join(o["passos"]))) for o in ins["oportunidades"]),
          "<h2>Precos do mesmo item</h2><table><tr><th>Item</th><th>Compras</th><th>Menor</th><th>Maior</th><th>Acima do menor</th></tr>%s</table>" % "".join(
              "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(x["item"]), x["compras"], e(x["min_txt"]), e(x["max_txt"]), e(x["excesso_txt"])) for x in ins["precos"]),
          "<h2>Compras previstas (30 dias)</h2><table><tr><th>Fornecedor</th><th>Subcategoria</th><th>Data</th><th>Valor tipico</th></tr>%s</table>" % "".join(
              "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(x["fornecedor"]), e(x["sub"]), e(x["data_txt"]), e(x["valor_txt"])) for x in ins["previstas"]),
          "<h2>Qualidade dos dados</h2><p>%s</p>" % e(ins["qualidade"].get("texto", "")),
          "<h2>Leitura dos PDFs de teste</h2><table><tr><th>Cenario</th><th>Resultado</th><th>Confianca</th><th>Conferir</th></tr>%s</table></body></html>" % "".join(
              "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(x["cenario"]), e(str(x["status"] or x["resultado"])), e(str(x["confianca"] or "-")), e(", ".join(x["duvidas"] or []) or "-")) for x in res_pdf.values())]
    open(os.path.join(OUT, "relatorio_insights.html"), "w", encoding="utf-8").write("".join(pg))

# =================================================================== 6) telas que leem os mesmos dados
log("\n== 6) Leituras da tela")
nt = api("notas", aba="todas", pagina=0)
ok(nt.get("ok") == "S", "banco de notas: %s notas" % (nt.get("contadores") or {}).get("todas"))
rv = api("revisao")
ok(rv.get("ok") == "S", "fila de revisao abre (%s)" % (rv.get("erro") or "ok"))
if recs:
    rr = api("recomendacao", k=sorted(recs, key=lambda x: -int(x["score"]))[0]["_k"])
    ok(rr.get("ok") == "S" and rr.get("evidencias") and rr.get("passos"), "detalhe da recomendacao traz evidencias, riscos e proximos passos")
x1 = res_pdf.get("pdf_p1.pdf") or {}
if x1.get("k"):
    n1 = nota_por_k(x1["k"])
    ok(bool((n1.get("leitura_pdf") or {}).get("camadas")), "detalhe da nota de PDF mostra as camadas da leitura (%d)" % len((n1.get("leitura_pdf") or {}).get("camadas") or []))

ias = {}
for papel, s, bom in SB.ia_log:
    a = ias.setdefault(papel, [0, 0, 0.0])
    a[0] += 1
    a[1] += bom
    a[2] += s
log("\nChamadas de IA: " + "; ".join("%s %d (%d com resposta, %.0fs)" % (k, v[0], v[1], v[2]) for k, v in sorted(ias.items())))
log("Tempo total: %.0fs" % (time.time() - t_ini))
log("\n%d falha(s)%s" % (len(falhas), "" if not falhas else ":\n - " + "\n - ".join(falhas)))
open(os.path.join(OUT, "resultado_%s.txt" % MODO), "w", encoding="utf-8").write("\n".join(linhas_saida))
if os.environ.get("NXS_IMPORT") != "1":
    sys.exit(1 if falhas else 0)
