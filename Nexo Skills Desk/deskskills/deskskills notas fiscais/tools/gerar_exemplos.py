# -*- coding: utf-8 -*-
"""Gera o conjunto de notas de exemplo (anonimizadas) em exemplos/ + gabarito.json.
Cenario de 12 meses que gera pelo menos 1 recomendacao de cada tipo e os casos de borda."""
import os, sys, json, random, datetime, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import RAIZ
random.seed(42)
OUT = os.path.join(RAIZ, "exemplos")
os.makedirs(OUT, exist_ok=True)
HOJE = datetime.date(2026, 10, 15)


def dv_cnpj(base12):
    v = [ord(c) - 48 for c in base12]
    for n in (12, 13):
        pesos = list(range(n - 7, 1, -1)) + list(range(9, 1, -1))
        s = sum(a * b for a, b in zip(v, pesos))
        v.append(0 if s % 11 < 2 else 11 - s % 11)
    return base12 + "".join(str(x) for x in v[12:])


def cnpj(seed):
    return dv_cnpj("%08d0001" % seed)


def cpf(base9):
    d = [int(x) for x in base9]
    for n in (9, 10):
        s = sum(d[i] * (n + 1 - i) for i in range(n))
        d.append((s * 10) % 11 % 10)
    return "".join(str(x) for x in d)


def chave(uf, data, cnpj_emit, serie, num):
    b = "%s%s%s55%03d%09d1%08d" % (uf, data.strftime("%y%m"), cnpj_emit, serie, num, random.randint(0, 99999999))
    s = sum(int(x) * [2, 3, 4, 5, 6, 7, 8, 9][i % 8] for i, x in enumerate(reversed(b)))
    dv = 11 - s % 11
    return b + str(0 if dv >= 10 else dv)


CLIENTE = {"cnpj": cnpj(73100001), "nome": "Industria Demo Nexo Ltda"}
OUTRO = {"cnpj": cnpj(55500009), "nome": "Outra Empresa Qualquer SA"}
F = {"pack": (cnpj(11222333), "Contract Packaging Embalagens Ltda", "SP"), "pap1": (cnpj(20304050), "Papelaria Central Ltda", "SP"),
     "pap2": (cnpj(20304060), "Escritorio Express Comercio Ltda", "RJ"), "pap3": (cnpj(20304070), "Office Mix Suprimentos Ltda", "MG"),
     "pap4": (cnpj(20304080), "Casa do Papel Distribuidora Ltda", "SP"), "tech": (cnpj(30405060), "TechParts Informatica Ltda", "SP"),
     "fil": (cnpj(40506070), "Plasticos Vale Embalagens Ltda", "PR"), "alnum": (dv_cnpj("12ABC34501DE"), "Nova Era Insumos Ltda", "SC")}
S = {"sunrise": (cnpj(60708090), "Project Sunrise Consultoria Ltda"), "rh": (cnpj(61708090), "Talentos Recrutamento e Selecao Ltda"),
     "fr1": (cnpj(62708090), "RotaSul Transportes Ltda"), "fr2": (cnpj(63708090), "Expresso Leste Cargas Ltda"), "fr3": (cnpj(64708090), "Via Norte Logistica Ltda"),
     "pf": (cpf("123456789"), "Joao da Silva Consultor")}
gab = []
seq = {"n": 1000}


def nfe(emit, dest, data, itens, cstat="100", tpnf="1", refs=(), nome=None, esperado=None, natop="Venda de mercadoria", sem_prot=False):
    seq["n"] += 1
    n = seq["n"]
    ch = chave("35", data, emit[0] if emit[0].isdigit() else "0" * 14, 1, n)
    dets, tot = "", 0.0
    for i, (desc, ncm, cfop, un, q, vu) in enumerate(itens):
        vp = round(q * vu, 2)
        tot += vp
        dets += ('<det nItem="%d"><prod><cProd>P%04d</cProd><xProd>%s</xProd><NCM>%s</NCM><CFOP>%s</CFOP><uCom>%s</uCom><qCom>%.4f</qCom><vUnCom>%.4f</vUnCom>'
                 '<vProd>%.2f</vProd></prod><imposto><ICMS><ICMS00><vICMS>0.00</vICMS></ICMS00></ICMS></imposto></det>') % (i + 1, i + 1, desc, ncm, cfop, un, q, vu, vp)
    refx = "".join("<NFref><refNFe>%s</refNFe></NFref>" % r for r in refs)
    dd = '<CNPJ>%s</CNPJ>' % dest[0]
    xml = ('<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00"><NFe><infNFe Id="NFe%s" versao="4.00">'
           '<ide><cUF>35</cUF><natOp>%s</natOp><mod>55</mod><serie>1</serie><nNF>%d</nNF><dhEmi>%sT10:00:00-03:00</dhEmi><tpNF>%s</tpNF>%s</ide>'
           '<emit><CNPJ>%s</CNPJ><xNome>%s</xNome><enderEmit><xMun>Sao Paulo</xMun><UF>%s</UF><cPais>1058</cPais><xPais>Brasil</xPais></enderEmit></emit>'
           '<dest>%s<xNome>%s</xNome></dest>%s<total><ICMSTot><vProd>%.2f</vProd><vFrete>0.00</vFrete><vSeg>0.00</vSeg><vDesc>0.00</vDesc><vIPI>0.00</vIPI>'
           '<vNF>%.2f</vNF></ICMSTot></total><pag><detPag><tPag>15</tPag><vPag>%.2f</vPag></detPag></pag></infNFe></NFe>%s</nfeProc>') % (
        ch, natop, n, data.isoformat(), tpnf, refx, emit[0], emit[1], emit[2] if len(emit) > 2 else "SP", dd, dest[1], dets, tot, tot, tot,
        "" if sem_prot else '<protNFe><infProt><chNFe>%s</chNFe><cStat>%s</cStat></infProt></protNFe>' % (ch, cstat))
    nome = nome or "nfe_%d.xml" % n
    open(os.path.join(OUT, nome), "w", encoding="utf-8").write(xml)
    gab.append({"arquivo": nome, "chave": ch, "data": data.isoformat(), "total": round(tot, 2), "esperado": esperado or "no_gasto"})
    return ch, n, tot


def nfse(prest, data, desc, cod, valor, nome=None, esperado=None, tomador=None):
    seq["n"] += 1
    n = seq["n"]
    idn = "NFS3550308%s%013d%013d" % ("2" if len(prest[0]) == 14 else "1", int(prest[0][:13]) if prest[0].isdigit() else 1, n)
    idn = idn[:53]
    doc = "<CNPJ>%s</CNPJ>" % prest[0] if len(prest[0]) == 14 else "<CPF>%s</CPF>" % prest[0]
    tom = tomador or CLIENTE
    xml = ('<?xml version="1.0" encoding="UTF-8"?><NFSe xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.00"><infNFSe Id="%s"><xLocEmi>Sao Paulo</xLocEmi>'
           '<nNFSe>%d</nNFSe><cStat>100</cStat><dhProc>%sT12:00:00-03:00</dhProc><emit>%s<xNome>%s</xNome><enderNac><UF>SP</UF></enderNac></emit>'
           '<valores><vLiq>%.2f</vLiq></valores><DPS><infDPS><dhEmi>%sT09:00:00-03:00</dhEmi><serie>1</serie><prest>%s</prest><toma><CNPJ>%s</CNPJ><xNome>%s</xNome></toma>'
           '<serv><cServ><cTribNac>%s</cTribNac><xDescServ>%s</xDescServ></cServ></serv><valores><vServPrest><vServ>%.2f</vServ></vServPrest></valores>'
           '</infDPS></DPS></infNFSe></NFSe>') % (idn, n, data.isoformat(), doc, prest[1], valor, data.isoformat(), doc, tom["cnpj"], tom["nome"], cod, desc, valor)
    nome = nome or "nfse_%d.xml" % n
    open(os.path.join(OUT, nome), "w", encoding="utf-8").write(xml)
    gab.append({"arquivo": nome, "data": data.isoformat(), "total": valor, "esperado": esperado or "no_gasto"})


def mes(k, dia=10):
    d = HOJE.replace(day=1)
    for _ in range(k):
        d = (d - datetime.timedelta(days=1)).replace(day=1)
    return d.replace(day=min(dia, 28))


C = (CLIENTE["cnpj"], CLIENTE["nome"])
# 1 Contrato de fornecimento: embalagens mensais, maior gasto, filme com preco variando ~22%
precos_filme = [38.0, 39.5, 41.0, 46.5, 40.0, 38.5, 44.0, 42.0, 39.0, 45.5, 43.0, 40.5]
for k in range(12):
    nfe(F["pack"], C, mes(k, 8 + k % 3), [("CAIXA PAPELAO ONDULADO 40X30X20 CM", "48191000", "5102", "UN", 1800, 4.10 + (k % 3) * 0.05),
                                          ("FILME STRETCH 500 MM 25 MICRAS", "39201099", "5102", "RL", 120, precos_filme[k])])
# 2 Tail spend: 16 compras pequenas de escritorio em 4 fornecedores
for k in range(16):
    f = F[("pap1", "pap2", "pap3", "pap4")[k % 4]]
    nfe(f, C, mes(k % 12, 3 + k), [("PAPEL SULFITE A4 75G RESMA 500 FL", "48025610", "5102", "RS", 20 + k, 24.9),
                                   ("CANETA ESFEROGRAFICA AZUL CX 50", "96081000", "5102", "CX", 2, 39.9)])
# 3 Formalizar servico: consultoria mensal + recrutamento (NFS-e nacional)
for k in range(10):
    nfse(S["sunrise"], mes(k, 5), "Consultoria em gestao - Project Sunrise - horas do mes", "170101", 7400.0 + k * 35)
for k in range(3):
    nfse(S["rh"], mes(2 + k * 3, 12), "Fee de recrutamento e selecao - vaga de engenharia", "170401", 9800.0)
# 4 Consolidar fornecedores: frete dividido entre 3 transportadoras
for k in range(12):
    nfse(S[("fr1", "fr2", "fr3")[k % 3]], mes(k, 20), "Frete rodoviario de cargas - coleta e entrega", "160201", 4200.0 + (k % 3) * 150)
# 6 Renegociar por volume: hardware dobrou contra o periodo anterior
for k in range(13, 22, 3):
    nfe(F["tech"], C, mes(k, 15), [("NOTEBOOK CORPORATIVO 14 POL I5 16GB", "84713012", "5102", "UN", 2, 4300.0)])
for k in range(0, 12, 3):
    nfe(F["tech"], C, mes(k, 15), [("NOTEBOOK CORPORATIVO 14 POL I5 16GB", "84713012", "5102", "UN", 3, 4350.0)])
# casos de borda
ch_c, n_c, _ = nfe(F["fil"], C, mes(2, 18), [("BOBINA PLASTICA POLIETILENO", "39201010", "5102", "KG", 300, 12.0)], cstat="101", esperado="cancelada")
ch_x, n_x, _ = nfe(F["fil"], C, mes(1, 22), [("BOBINA PLASTICA POLIETILENO", "39201010", "5102", "KG", 250, 12.2)], esperado="cancelada (evento depois)")
ev = ('<?xml version="1.0" encoding="UTF-8"?><procEventoNFe xmlns="http://www.portalfiscal.inf.br/nfe" versao="1.00"><evento><infEvento><chNFe>%s</chNFe>'
      '<dhEvento>%sT15:00:00-03:00</dhEvento><tpEvento>110111</tpEvento></infEvento></evento><retEvento><infEvento><cStat>135</cStat></infEvento></retEvento></procEventoNFe>') % (ch_x, mes(1, 23).isoformat())
open(os.path.join(OUT, "evento_cancelamento.xml"), "w", encoding="utf-8").write(ev)
gab.append({"arquivo": "evento_cancelamento.xml", "esperado": "cancelamento"})
ch_o, n_o, _ = nfe(F["pack"], C, mes(3, 2), [("CAIXA PAPELAO ONDULADO 40X30X20 CM", "48191000", "5102", "UN", 200, 4.10)])
nfe((C[0], C[1], "SP"), (F["pack"][0], F["pack"][1]), mes(3, 6), [("CAIXA PAPELAO ONDULADO 40X30X20 CM", "48191000", "5202", "UN", 50, 4.10)], refs=[ch_o],
    natop="Devolucao de compra", esperado="fora (devolucao abatida)")
nfe(F["tech"], C, mes(4, 9), [("NOTEBOOK PARA CONSERTO", "84713012", "5915", "UN", 1, 4300.0)], natop="Remessa para conserto", esperado="fora (remessa)")
nfe(F["alnum"], C, mes(5, 9), [("RESINA PP INJECAO", "39021020", "5922", "KG", 1000, 9.5)], natop="Venda para entrega futura", esperado="fora (adiantamento)")
nfe(F["alnum"], C, mes(4, 9), [("RESINA PP INJECAO", "39021020", "5117", "KG", 1000, 9.5)], natop="Entrega de venda futura", esperado="no_gasto (CNPJ com letras)")
nfe(F["pap1"], (OUTRO["cnpj"], OUTRO["nome"]), mes(2, 4), [("PAPEL SULFITE A4 75G RESMA 500 FL", "48025610", "5102", "RS", 10, 24.9)], esperado="problema (outro CNPJ)")
nfse(S["pf"], mes(3, 14), "Servico de consultoria tecnica pessoa fisica", "170101", 3500.0, esperado="no_gasto (CPF mascarado)")
nfe(F["pap2"], C, mes(1, 5), [("ITEM MUITO DIFERENTE SEM PISTA XPTO", "99999999", "5102", "UN", 3, 120.0)], esperado="revisao")
# invoice estrangeira (planilha) e duplicada
inv = [{"tipo": "Invoice", "numero": "INV-2026-%03d" % (k + 1), "data": mes(k * 4, 11).isoformat(), "fornecedor_doc": "", "fornecedor_nome": "Global Molds Inc",
        "pais": "Estados Unidos", "moeda": "USD", "comprador_doc": CLIENTE["cnpj"],
        "itens": [{"descricao": "Injection mold maintenance service", "quantidade": 1, "unidade": "SV", "valor_total": 2500 + k * 100, "servico": "1401"}]} for k in range(3)]
json.dump(inv, open(os.path.join(OUT, "invoices_usd.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
gab.append({"arquivo": "invoices_usd.json", "esperado": "3 notas em USD (Estados Unidos)"})
import shutil
shutil.copy(os.path.join(OUT, gab[0]["arquivo"]), os.path.join(OUT, "duplicada_" + gab[0]["arquivo"]))
gab.append({"arquivo": "duplicada_" + gab[0]["arquivo"], "esperado": "ja_existia"})
open(os.path.join(OUT, "nao_e_nota.xml"), "w", encoding="utf-8").write("<?xml version='1.0'?><pedido><numero>1</numero></pedido>")
gab.append({"arquivo": "nao_e_nota.xml", "esperado": "nao_e_nota"})
json.dump({"cliente": CLIENTE, "notas": gab}, open(os.path.join(OUT, "gabarito.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("gerados:", len(gab), "arquivos/casos; cliente", CLIENTE)
