# -*- coding: utf-8 -*-
"""R19: gera as planilhas de carga do Nexo, prontas para subir, a partir dos dados lidos AO VIVO (r19_live).

Saidas (na pasta passada em argv[1]):
  NEXO_MasterData_Catalogo_parte1.xlsx / parte2.xlsx  -> Configuracoes RC (8276) > 06 Master Data > Subir planilha (max 500 por envio)
  NEXO_Fornecedores.csv                                -> Central de Compradores (8784) > Fornecedores > Importar planilha (CSV)
  NEXO_Centros_de_Custo.csv                            -> Central de Compradores (8784) > Centros de custo > Importar planilha (CSV)
Nada e gravado no Desk por este script.
"""
import os, re, sys, json, zlib, unicodedata
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

LIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live")
DEST = sys.argv[1]

OFICIAIS = ["TI e Tecnologia", "Facilities e Infraestrutura", "Administrativo e Escritorio", "Marketing e Eventos", "RH e Treinamento", "Operacoes e Logistica"]
TI, FAC, ADM, MKT, RH, OPS = OFICIAIS

# codigo antigo do catalogo -> (categoria oficial, subcategoria legivel, conta contabil, pool de fornecedores)
MAPA = {
    "TI-HARDWARE": (TI, "Hardware e periféricos", "4.1.2.01", "TI-HARDWARE"),
    "TI-INFRA": (TI, "Infraestrutura de rede e energia", "4.1.2.02", "TI-REDES"),
    "TI-SUPRIM": (TI, "Suprimentos de impressão", "4.1.2.03", "TI-HARDWARE"),
    "SERV-TI": (TI, "Serviços de TI", "4.1.3.05", "TI e Tecnologia"),
    "SERV-MANUT": (FAC, "Manutenção predial e técnica", "4.1.4.05", "FAC-ENG"),
    "SERV-FACILITIES": (FAC, "Limpeza e segurança patrimonial", "4.1.4.06", "FAC-CONS"),
    "FACILITIES-LIMPEZA": (FAC, "Materiais de limpeza e higiene", "4.1.4.03", "FAC-CONS"),
    "SEG-INCENDIO": (FAC, "Prevenção e combate a incêndio", "4.1.4.04", "FAC-GERAL"),
    "FACILITIES-CLIMA": (FAC, "Climatização", "4.1.4.02", "FAC-ENG"),
    "SEG-CFTV": (FAC, "Segurança eletrônica (CFTV)", "4.1.4.04", "FAC-GERAL"),
    "SEG-SINALIZACAO": (FAC, "Sinalização de segurança", "4.1.4.04", "FAC-GERAL"),
    "FACILITIES-ELETR": (FAC, "Iluminação e elétrica predial", "4.1.4.02", "FAC-ENG"),
    "FACILITIES-UTIL": (FAC, "Utilidades (gás GLP)", "4.1.4.07", "FAC-GERAL"),
    "CONST-BASICO": (FAC, "Materiais de construção civil", "4.1.4.08", "FAC-ENG"),
    "SERV-ENG": (FAC, "Engenharia e topografia", "4.1.4.09", "FAC-ENG"),
    "MRO-ELETRICA": (FAC, "Material elétrico", "4.1.4.02", "FAC-ENG"),
    "MRO-HIDRAULICA": (FAC, "Material hidráulico", "4.1.4.08", "FAC-ENG"),
    "MRO-PINTURA": (FAC, "Tintas e pintura", "4.1.4.08", "FAC-ENG"),
    "MRO-ESCRIT": (ADM, "Material de escritório e papelaria", "4.1.1.01", "ADM-PAPEL"),
    "MOB-ESCRIT": (ADM, "Mobiliário de escritório", "4.1.1.02", "ADM-MOB"),
    "SERV-CONSULT": (ADM, "Consultoria, auditoria e compliance", "4.1.1.05", "NOVO-CONSULT"),
    "SERV-ADM": (ADM, "Serviços administrativos e tradução", "4.1.1.06", "NOVO-CONSULT"),
    "SERV-MKT": (MKT, "Comunicação, gráfica e audiovisual", "4.1.6.01", "MKT"),
    "SERV-RH": (RH, "Recrutamento e seleção", "4.1.7.01", "NOVO-RH"),
    "SERV-TREIN": (RH, "Treinamento e capacitação (NRs)", "4.1.7.02", "NOVO-TREIN"),
    "EPI-PROTECAO": (OPS, "EPI - proteção individual", "4.1.5.01", "NOVO-EPI"),
    "LOG-EMBALAGEM": (OPS, "Embalagens", "4.1.5.02", "LOG-EMBALAGEM"),
    "SERV-LOG": (OPS, "Frete, transporte e despacho aduaneiro", "4.1.5.03", "NOVO-LOG"),
    "EQUIP-MOVIM": (OPS, "Equipamentos de movimentação", "4.1.5.04", "NOVO-MOVIM"),
    "MOB-INDUSTRIAL": (OPS, "Mobiliário industrial", "4.1.5.04", "NOVO-MOVIM"),
    "MRO-MECANICA": (OPS, "Componentes mecânicos", "4.1.5.05", "MRO-FIXACAO"),
    "MRO-FERRAMENTA": (OPS, "Ferramentas", "4.1.5.06", "MRO-FERR"),
    "MRO-FIXACAO": (OPS, "Fixadores industriais", "4.1.5.05", "MRO-FIXACAO"),
    "MRO-TRANSM": (OPS, "Transmissão (correias)", "4.1.5.05", "MRO-FIXACAO"),
    "MRO-METAIS": (OPS, "Chapas e metais", "4.1.5.05", "MRO-FIXACAO"),
    "MRO-LUBRIF": (OPS, "Lubrificantes", "4.1.5.07", "MRO-FIXACAO"),
}
# itens que ja estavam com categoria oficial (cadastro manual antigo)
MANUAIS = {
    "MAT-0001": (TI, "Hardware e periféricos", "4.1.2.01", "TI-HARDWARE", "84713012"),
    "MAT-0010": (TI, "Hardware e periféricos", "4.1.2.01", "TI-HARDWARE", "85285210"),
    "SRV-0007": (TI, "Software e licenças", "4.1.3.06", "TI e Tecnologia", ""),
    "SRV-0020": (FAC, "Manutenção predial e técnica", "4.1.4.05", "FAC-ENG", ""),
    "MAT-0002": (ADM, "Mobiliário de escritório", "4.1.1.02", "ADM-MOB", "94013000"),
}
CAT_FORN_OFICIAL = {"LOG-EMBALAGEM": OPS, "MRO-FIXACAO": OPS, "TI-HARDWARE": TI, "Compras - Material - Brinde/Doação": MKT}
UNIDS = {"un": "UN", "serviço": "Servico", "servico": "Servico", "licenca": "Licenca", "licença": "Licenca", "mensalidade": "Mensalidade", "diaria": "Diaria", "hora": "Hora", "kg": "Kg", "caixa": "Caixa", "outro": "Outro"}
SERVICO_NCM = "NAO SE APLICA (servico)"

SINONIMOS = {
    "notebook": "laptop,computador portatil", "monitor": "tela,display", "headset": "fone de ouvido,audio", "teclado": "keyboard,periferico",
    "mouse": "periferico", "toner": "cartucho,impressora", "nobreak": "ups,energia", "rack": "gabinete,servidor", "switch": "rede,lan",
    "luva": "epi,protecao das maos", "máscara": "respirador,pff2,epi", "capacete": "epi,protecao da cabeca", "óculos": "epi,protecao ocular",
    "botina": "calcado de seguranca,epi", "protetor": "epi,auricular", "extintor": "incendio,brigada", "câmera": "cftv,seguranca,camera ip",
    "ar-condicionado": "climatizacao,split,hvac", "climatização": "hvac,ar condicionado", "iluminação": "lampada,led", "gás": "glp,botijao",
    "caixa": "papelao,embalagem", "filme": "stretch,paletizacao", "fita": "adesiva,isolante", "papel": "sulfite,a4,resma", "cadeira": "assento,ergonomia",
    "parafuso": "fixador,porca", "rolamento": "mancal,mecanica", "filtro": "elemento filtrante", "correia": "transmissao,polia", "chapa": "metal,aco",
    "óleo": "lubrificante", "tinta": "pintura,esmalte", "cimento": "obra,construcao", "argamassa": "obra,construcao", "paleteira": "transpaleteira,movimentacao",
    "pneu": "empilhadeira,roda", "consultoria": "assessoria,projeto", "auditoria": "compliance,conformidade", "treinamento": "capacitacao,curso,nr",
    "recrutamento": "selecao,contratacao,rh", "transporte": "frete,logistica", "frete": "transporte,logistica", "despachante": "aduaneiro,importacao,comex",
    "limpeza": "conservacao,higiene", "segurança": "vigilancia,portaria", "manutenção": "reparo,preventiva,corretiva", "suporte": "help desk,service desk",
    "catering": "buffet,alimentacao,evento", "tradução": "traducao,idiomas", "impressão": "grafica,banner,folder", "locação": "aluguel",
    "topografia": "levantamento,georreferenciamento", "calibração": "metrologia,instrumentos", "licenca": "software,assinatura", "licença": "software,assinatura",
    "desenvolvimento": "software,integracao,sistemas", "material": "insumo",
}
GENERICO = re.compile(r" - (Configuração Avançada|Linha Premium|Kit de Reposição|Modelo Standard|Lote Especial|Edição Reduzida|Pacote Corporativo|Versão Compacta) \d+$")

def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

def h(s):
    return zlib.crc32(s.encode("utf-8"))

def cnpj_valido(base12):
    def dv(nums, pesos):
        s = sum(int(a) * b for a, b in zip(nums, pesos)) % 11
        return "0" if s < 2 else str(11 - s)
    d1 = dv(base12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    d2 = dv(base12 + d1, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    c = base12 + d1 + d2
    return "%s.%s.%s/%s-%s" % (c[0:2], c[2:5], c[5:8], c[8:12], c[12:14])

# ---------------------------------------------------------------- fornecedores
cli = json.load(open(os.path.join(LIVE, "fornecedores.json"), encoding="utf-8"))
def cat_de(obs):
    m = re.search(r"Categoria:\s*([^\n\r]+)", str(obs or ""), re.I)
    return m.group(1).strip() if m else ""

def descricao_forn(nome, cat):
    n = sem_acento(nome.lower())
    if cat == "TI e Tecnologia":
        if "cloud" in n or "nuvem" in n: return "Serviços de computação em nuvem, hospedagem de servidores, backup gerenciado e licenciamento de software corporativo (Microsoft 365, antivírus)", "TI e Tecnologia"
        if "dados" in n or "data" in n: return "Serviços de dados e BI: dashboards, integração de bases e sistemas, suporte técnico de TI e licenças de software", "TI e Tecnologia"
        if "rede" in n or "net" in n or "telecom" in n: return "Manutenção de infraestrutura de rede, cabeamento estruturado, Wi-Fi corporativo e suporte técnico de TI nível 2", "TI e Tecnologia"
        return "Desenvolvimento e integração de sistemas (ERP/TOTVS), sustentação de software, suporte técnico de TI nível 1 e 2 e licenças de software", "TI e Tecnologia"
    if cat == "TI-HARDWARE":
        if "rede" in n: return "Equipamentos de rede e infraestrutura de TI: switches, racks 12U/44U, organizadores de cabos, nobreaks e cabeamento estruturado", "TI-REDES"
        return "Revenda de notebooks, desktops, monitores, periféricos de TI (teclado, mouse, headset), toner e cartuchos para impressora", "TI-HARDWARE"
    if cat == "Facilities e Infraestrutura":
        if "conserva" in n or "limp" in n: return "Limpeza e conservação predial, portaria e segurança patrimonial, produtos de limpeza, papel higiênico e descartáveis", "FAC-CONS"
        if "engenharia" in n or "manut" in n or "obra" in n: return "Manutenção predial, elétrica e hidráulica, climatização (ar-condicionado split e HVAC), pintura, iluminação LED e pequenas obras civis", "FAC-ENG"
        return "Facilities: extintores e recarga, sinalização de segurança, câmeras de CFTV, gás GLP, manutenção predial e serviços gerais", "FAC-GERAL"
    if cat == "Administrativo e Escritorio":
        if "organiza" in n or "movel" in n or "mobil" in n: return "Mobiliário de escritório: cadeiras ergonômicas, mesas, armários, gaveteiros e organização de arquivos", "ADM-MOB"
        return "Papel sulfite A4, papelaria, material de escritório (post-it, canetas, pastas) e suprimentos de impressão", "ADM-PAPEL"
    if cat == "Marketing e Eventos":
        if "cenograf" in n or "evento" in n: return "Cenografia, montagem de estandes, organização de eventos corporativos e locação de equipamento audiovisual (projetor, som, telão)", "MKT"
        return "Agência de comunicação e marketing: campanhas, impressão gráfica (banners, folders), locação de audiovisual e gestão de redes sociais", "MKT"
    if cat == "LOG-EMBALAGEM":
        return "Fabricação e distribuição de embalagens: caixas de papelão, filme stretch para paletização, fitas adesivas e etiquetas", "LOG-EMBALAGEM"
    if cat == "MRO-FIXACAO":
        if "ferrament" in n: return "Ferramentas manuais e elétricas portáteis (parafusadeiras, furadeiras, esmerilhadeiras), abrasivos e acessórios industriais", "MRO-FERR"
        return "Fixadores industriais (parafusos, porcas, arruelas em aço carbono, inox e zincado), rolamentos, correias, chapas metálicas e lubrificantes", "MRO-FIXACAO"
    if cat == "Compras - Material - Brinde/Doação":
        return "Brindes corporativos personalizados: canecas, camisetas, squeezes, kits de boas-vindas, materiais promocionais e itens para doação", "BRINDE"
    return "", ""

forn_rows, pools = [], {}
for c in cli:
    nome = str(c.get("Fantasia") or "").strip()
    if not nome or nome.startswith("[TESTE REG]"):
        continue
    cat_ant = cat_de(c.get("Observacoes"))
    desc, pool = descricao_forn(nome, cat_ant)
    if not desc:
        continue
    forn_rows.append({"nome": nome, "cnpj": c.get("Cnpj", ""), "email": c.get("Email", ""), "categoria": CAT_FORN_OFICIAL.get(cat_ant, cat_ant), "descricao": desc, "_novo": False})
    pools.setdefault(pool, []).append(nome)

NOVOS = [  # fornecedores que faltam na base para cobrir categorias do catalogo (RH, EPI, logistica, movimentacao, consultoria)
    ("NOVO-RH", RH, "Talentos Brasil Recrutamento Ltda", "Recrutamento e seleção de profissionais (júnior, pleno, sênior e executivos), hunting, testes e avaliação comportamental"),
    ("NOVO-RH", RH, "Pessoas & Carreira Consultoria em RH Ltda", "Consultoria de RH: recrutamento e seleção, mapeamento de cargos e salários, pesquisa de clima e onboarding"),
    ("NOVO-RH", RH, "Seleta RH Serviços Temporários Ltda", "Mão de obra temporária e terceirizada, recrutamento em massa e seleção para posições operacionais e administrativas"),
    ("NOVO-TREIN", RH, "Instituto Seguro Treinamentos NR Ltda", "Treinamentos de segurança do trabalho NR-10, NR-12, NR-33 e NR-35, brigada de incêndio e primeiros socorros com certificado"),
    ("NOVO-TREIN", RH, "Capacita Educação Corporativa Ltda", "Educação corporativa: cursos in company, treinamentos de liderança, Excel e ferramentas, plataforma EAD e trilhas de capacitação"),
    ("NOVO-TREIN", RH, "Norma Segura Capacitação Industrial Ltda", "Capacitação técnica industrial e treinamentos normativos (NR-10, NR-12, NR-35), operação de empilhadeira e ponte rolante"),
    ("NOVO-EPI", OPS, "Proteger EPIs e Uniformes Ltda", "EPI - equipamentos de proteção individual: luvas nitrílicas e de vaqueta, máscaras PFF2/PFF3, óculos, capacetes e protetores auriculares"),
    ("NOVO-EPI", OPS, "Segura Mais Distribuidora de EPI Ltda", "Distribuição de EPI e segurança do trabalho: botinas, luvas, respiradores, cintos de segurança para trabalho em altura e uniformes"),
    ("NOVO-EPI", OPS, "Vida Forte Equipamentos de Segurança Ltda", "Equipamentos de proteção individual e coletiva: máscaras de proteção respiratória, luvas, aventais, cones e fitas de sinalização"),
    ("NOVO-LOG", OPS, "Rota Certa Transportes Rodoviários Ltda", "Transporte e frete rodoviário de carga fechada e fracionada, coleta e entrega programada e armazenagem"),
    ("NOVO-LOG", OPS, "Porto Seguro Comex Despachos Aduaneiros Ltda", "Despachante aduaneiro: desembaraço de importação e exportação, classificação fiscal (NCM), frete internacional e seguro de carga"),
    ("NOVO-LOG", OPS, "Expressa Cargas e Logística Ltda", "Logística e frete: transporte rodoviário, entregas urbanas (last mile), cross docking e gestão de estoques"),
    ("NOVO-MOVIM", OPS, "Movimenta Equipamentos Industriais Ltda", "Equipamentos de movimentação de carga: paleteiras manuais e elétricas, empilhadeiras, pneus para empilhadeira e carrinhos plataforma"),
    ("NOVO-MOVIM", OPS, "Armazém Ideal Estruturas e Mobiliário Industrial Ltda", "Mobiliário industrial e armazenagem: estantes, porta-paletes, bancadas, carrinhos plataforma e locação de empilhadeiras"),
    ("NOVO-CONSULT", ADM, "Prisma Consultoria e Auditoria Empresarial Ltda", "Consultoria em procurement estratégico, auditoria de conformidade, compliance e due diligence de fornecedores"),
    ("NOVO-CONSULT", ADM, "Integra Compliance e Gestão de Riscos Ltda", "Compliance, gestão de riscos, auditoria interna, due diligence de terceiros e adequação à LGPD"),
    ("NOVO-CONSULT", ADM, "Verbo Traduções Técnicas e Juramentadas Ltda", "Tradução técnica e juramentada (inglês, espanhol, português), revisão de contratos e serviços administrativos de apoio"),
    ("NOVO-CONSULT", MKT, "Sabor Corporativo Buffet e Eventos Ltda", "Catering para eventos corporativos: coffee break, almoço executivo, coquetel e jantar, com equipe de garçons e montagem"),
]
nomes_exist = set(r["nome"].lower() for r in forn_rows)
cnpjs_exist = set(re.sub(r"\D", "", r["cnpj"]) for r in forn_rows)
for i, (pool, cat, nome, desc) in enumerate(NOVOS):
    assert nome.lower() not in nomes_exist, nome
    base = "%08d0001" % (41000000 + h(nome) % 900000)
    cn = cnpj_valido(base)
    assert re.sub(r"\D", "", cn) not in cnpjs_exist
    dom = re.sub(r"[^a-z0-9]+", "-", sem_acento(nome.lower()).replace(" ltda", "")).strip("-")
    forn_rows.append({"nome": nome, "cnpj": cn, "email": "comercial@%s.example.com" % dom, "categoria": cat, "descricao": desc, "_novo": True})
    pools.setdefault(pool, []).append(nome)
# catering vai para fornecedor de eventos; traducao/consultoria para os demais
pools["NOVO-CATERING"] = ["Sabor Corporativo Buffet e Eventos Ltda"] + [n for n in pools.get("MKT", []) if "cenograf" in sem_acento(n.lower())][:3]

# ---------------------------------------------------------------- catalogo
cat = json.load(open(os.path.join(LIVE, "t17.json"), encoding="utf-8"))
cat.sort(key=lambda r: str(r.get("Campo26")))

def palavras(desc, sub, categoria, tipo):
    base = desc.split(" - ")[0]
    var = desc.split(" - ")[1] if " - " in desc else ""
    ks = []
    for w in re.findall(r"[\wÀ-ú\-]+", base.lower()):
        if len(w) >= 3 and w not in ("para", "com", "industrial", "geral", "diverso", "dos", "das", "por"):
            ks.append(w)
            if w in SINONIMOS:
                ks += SINONIMOS[w].split(",")
    if var and not GENERICO.search(desc):
        ks.append(var.lower())
    ks += [sub.lower(), categoria.lower(), tipo]
    out, vis = [], set()
    for k in ks:
        k = k.strip()
        if k and k not in vis:
            vis.add(k); out.append(k)
    return ",".join(out)[:300]

linhas_cat, avisos = [], {"descricao_generica": 0}
for r in cat:
    cod = str(r.get("Campo26")).strip()
    desc = str(r.get("Campo27")).strip()
    antigo = str(r.get("Campo28")).strip()
    tipo = "servico" if cod.startswith("SRV") else "material"
    if cod in MANUAIS:
        categoria, sub, conta, pool, ncm_fix = MANUAIS[cod]
    else:
        categoria, sub, conta, pool = MAPA[antigo]
        ncm_fix = ""
        if antigo == "SERV-ADM" and re.search(r"(?i)catering|coffee|coquetel|jantar|almo", desc):
            categoria, sub, conta, pool = MKT, "Eventos corporativos e catering", "4.1.6.02", "NOVO-CATERING"
    un = UNIDS.get(str(r.get("Campo30", "")).strip().lower(), "Outro")
    preco = float(str(r.get("Campo31", "0")).replace(".", "").replace(",", ".") if "," in str(r.get("Campo31", "")) else str(r.get("Campo31", "0")))
    ncm = str(r.get("Campo34") or "").strip() or ncm_fix or (SERVICO_NCM if tipo == "servico" else "")
    assert ncm, cod
    lista = pools[pool]
    forn = lista[h(cod) % len(lista)]
    ativo = (str(r.get("Campo36") or "S").strip().upper() or "S")[:1]
    if GENERICO.search(desc):
        avisos["descricao_generica"] += 1
    linhas_cat.append([cod, desc, categoria, sub, un, round(preco, 2), "BRL", forn, ncm, conta, ativo, palavras(desc, sub, categoria, tipo)])

CAB_CAT = ["codigo", "descricao", "categoria", "subcategoria", "unidade", "preco_referencia", "moeda", "fornecedor_padrao", "ncm", "conta_contabil", "ativo", "palavras_chave"]

def grava_xlsx(nome, linhas):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "masterdata"
    ws.append(CAB_CAT)
    for l in linhas:
        ws.append(l)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F3A8A"); c.alignment = Alignment(vertical="center")
    larg = [12, 60, 28, 34, 12, 16, 7, 42, 24, 14, 6, 80]
    for i, w in enumerate(larg):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = w
    for row in ws.iter_rows(min_row=2):
        for idx in (0, 8, 9):
            row[idx].number_format = "@"
        row[5].number_format = "0.00"
    ws.freeze_panes = "A2"
    p = os.path.join(DEST, nome)
    wb.save(p)
    return p

meio = 250
p1 = grava_xlsx("NEXO_MasterData_Catalogo_parte1.xlsx", linhas_cat[:meio])
p2 = grava_xlsx("NEXO_MasterData_Catalogo_parte2.xlsx", linhas_cat[meio:])

def csv_pv(nome, cab, linhas):
    def q(v):
        v = str(v)
        return '"' + v.replace('"', '""') + '"' if any(ch in v for ch in ';"\n\r') else v
    txt = "\ufeff" + "\r\n".join(";".join(q(x) for x in l) for l in [cab] + linhas) + "\r\n"
    p = os.path.join(DEST, nome)
    open(p, "w", encoding="utf-8", newline="").write(txt)
    return p

# fornecedores: novos primeiro (assim um envio parcial ja cobre as categorias que faltavam)
forn_rows.sort(key=lambda r: (not r["_novo"], r["categoria"], r["nome"]))
p3 = csv_pv("NEXO_Fornecedores.csv", ["nome", "cnpj", "email", "categoria", "descricao"], [[r["nome"], r["cnpj"], r["email"], r["categoria"], r["descricao"]] for r in forn_rows])

# centros de custo: arvore empresa -> unidade -> centro (pai = codigo do centro superior; raiz sem pai)
EMP = "Iagentics"
CC = [
    ("Matriz São Paulo", "DIR-000", "Diretoria Geral", ""),
    ("Matriz São Paulo", "TI-100", "Tecnologia da Informação", "DIR-000"),
    ("Matriz São Paulo", "TI-110", "Infraestrutura e Redes", "TI-100"),
    ("Matriz São Paulo", "TI-120", "Sistemas e Desenvolvimento", "TI-100"),
    ("Matriz São Paulo", "TI-130", "Suporte e Service Desk", "TI-100"),
    ("Matriz São Paulo", "ADM-200", "Administrativo e Financeiro", "DIR-000"),
    ("Matriz São Paulo", "ADM-210", "Controladoria e Contabilidade", "ADM-200"),
    ("Matriz São Paulo", "ADM-220", "Compras e Suprimentos", "ADM-200"),
    ("Matriz São Paulo", "ADM-230", "Jurídico e Compliance", "ADM-200"),
    ("Matriz São Paulo", "MKT-300", "Marketing e Comunicação", "DIR-000"),
    ("Matriz São Paulo", "MKT-310", "Eventos e Patrocínios", "MKT-300"),
    ("Matriz São Paulo", "MKT-320", "Marketing Digital", "MKT-300"),
    ("Matriz São Paulo", "RH-400", "Recursos Humanos", "DIR-000"),
    ("Matriz São Paulo", "RH-410", "Recrutamento e Seleção", "RH-400"),
    ("Matriz São Paulo", "RH-420", "Treinamento e Desenvolvimento", "RH-400"),
    ("Matriz São Paulo", "FAC-500", "Facilities Matriz", "DIR-000"),
    ("Matriz São Paulo", "FAC-510", "Manutenção Predial Matriz", "FAC-500"),
    ("Matriz São Paulo", "FAC-520", "Limpeza e Segurança Patrimonial Matriz", "FAC-500"),
    ("Filial Rio de Janeiro", "COM-600", "Comercial Rio de Janeiro", "DIR-000"),
    ("Filial Rio de Janeiro", "COM-610", "Vendas Corporativas RJ", "COM-600"),
    ("Filial Rio de Janeiro", "FAC-530", "Facilities Filial RJ", "FAC-500"),
    ("Centro de Distribuição Campinas", "OPS-700", "Operações e Logística", "DIR-000"),
    ("Centro de Distribuição Campinas", "OPS-710", "Armazenagem e Expedição", "OPS-700"),
    ("Centro de Distribuição Campinas", "OPS-720", "Transporte e Frete", "OPS-700"),
    ("Centro de Distribuição Campinas", "OPS-730", "Manutenção Industrial e MRO", "OPS-700"),
    ("Centro de Distribuição Campinas", "OPS-740", "Segurança do Trabalho (EPI)", "OPS-700"),
    ("Centro de Distribuição Campinas", "FAC-540", "Facilities CD Campinas", "FAC-500"),
    ("Centro de Distribuição Campinas", "OPS-790", "Projeto Piloto Automação (encerrado)", "OPS-700"),
]
cc_linhas = [[EMP, u, c, d, p, "N" if c == "OPS-790" else "S"] for (u, c, d, p) in CC]
p4 = csv_pv("NEXO_Centros_de_Custo.csv", ["empresa", "unidade", "codigo", "descricao", "pai", "ativo"], cc_linhas)

print(json.dumps({"catalogo": len(linhas_cat), "parte1": meio, "parte2": len(linhas_cat) - meio, "fornecedores": len(forn_rows),
                  "fornecedores_novos": sum(1 for r in forn_rows if r["_novo"]), "centros": len(cc_linhas), "avisos": avisos,
                  "arquivos": [p1, p2, p3, p4]}, ensure_ascii=False, indent=1))
