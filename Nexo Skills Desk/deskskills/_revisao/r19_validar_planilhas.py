# -*- coding: utf-8 -*-
"""R19: valida as planilhas da raiz com as MESMAS regras dos parsers ao vivo (8276/8684, 8784 front+backend). So leitura."""
import os, re, sys, json, collections
import openpyxl
R = sys.argv[1]
OFICIAIS = ["TI e Tecnologia", "Facilities e Infraestrutura", "Administrativo e Escritorio", "Marketing e Eventos", "RH e Treinamento", "Operacoes e Logistica"]
UNIDS = ["UN", "Servico", "Licenca", "Mensalidade", "Diaria", "Hora", "Kg", "Caixa", "Outro"]
erros = []
def falha(m):
    erros.append(m); print("  [FALHA]", m)

def taxa(nome, linhas, cab):
    print("  preenchimento por coluna (%d linhas):" % len(linhas))
    for k in cab:
        n = sum(1 for l in linhas if str(l.get(k, "")).strip())
        print("    %-18s %4d/%-4d %5.1f%%" % (k, n, len(linhas), 100.0 * n / len(linhas)))
        if n < len(linhas) and not (nome == "cc" and k == "pai"):
            falha("%s: coluna %s com %d vazios" % (nome, k, len(linhas) - n))

# ---------- Master Data (igual PARSE_MasterData: openpyxl read_only, ws ativo, cabecalho na linha 1)
CAMPOS = ["codigo", "descricao", "categoria", "subcategoria", "unidade", "preco_referencia", "moeda", "fornecedor_padrao", "ncm", "conta_contabil", "ativo", "palavras_chave"]
todos = []
for arq in ("NEXO_MasterData_Catalogo_parte1.xlsx", "NEXO_MasterData_Catalogo_parte2.xlsx"):
    print("==", arq)
    wb = openpyxl.load_workbook(os.path.join(R, arq), read_only=True, data_only=True)
    ws = wb.active
    lw = list(ws.iter_rows(values_only=True))
    cab = [str(c or "").strip() for c in lw[0]]
    if cab != CAMPOS: falha("%s cabecalho diferente do modelo: %s" % (arq, cab))
    regs = []
    for linha in lw[1:]:
        if not any(v is not None and str(v).strip() for v in linha): continue
        regs.append({cab[i]: (linha[i] if i < len(linha) else "") for i in range(len(cab)) if cab[i]})
    regs = [{str(k).strip(): ("" if v is None else str(v).strip()) for k, v in r.items()} for r in regs]
    print("  registros:", len(regs), "(limite 500 por envio)")
    if len(regs) > 500: falha("%s acima de 500" % arq)
    taxa("masterdata", regs, CAMPOS)
    for r in regs:
        if r["categoria"] not in OFICIAIS: falha("categoria fora da lista oficial: %s %s" % (r["codigo"], r["categoria"]))
        if r["unidade"] not in UNIDS: falha("unidade invalida: %s %s" % (r["codigo"], r["unidade"]))
        if not re.match(r"^\d+(\.\d+)?$", r["preco_referencia"]) or float(r["preco_referencia"]) <= 0: falha("preco invalido %s %s" % (r["codigo"], r["preco_referencia"]))
        if r["ativo"] not in ("S", "N"): falha("ativo invalido %s" % r["codigo"])
        if len(r["descricao"].split()) < 3: falha("descricao curta %s" % r["codigo"])
        if len(r["palavras_chave"].split(",")) < 4: falha("poucas palavras-chave %s" % r["codigo"])
        if r["codigo"].startswith("MAT") and not re.match(r"^\d{8}$", r["ncm"]): falha("NCM de material invalido %s %s" % (r["codigo"], r["ncm"]))
    todos += regs
cods = collections.Counter(r["codigo"] for r in todos)
dup = [c for c, k in cods.items() if k > 1]
if dup: falha("codigos repetidos entre as partes: %s" % dup[:5])
print("  total catalogo:", len(todos), "| por categoria:", dict(collections.Counter(r["categoria"] for r in todos)))
print("  exemplos de preco como o sistema vai gravar:", [r["preco_referencia"] for r in todos[:4]])

# ---------- Fornecedores (porta do parseCSV/lerCSV do 8784 + regras do PARSE_ImportarFornecedores)
def parse_csv(txt):
    txt = txt.lstrip("\ufeff")
    first = re.split(r"\r?\n", txt)[0]
    sep = ";" if first.count(";") + 1 >= first.count(",") + 1 else ","
    rows, row, cur, q, i = [], [], "", False, 0
    while i < len(txt):
        ch = txt[i]
        if q:
            if ch == '"':
                if i + 1 < len(txt) and txt[i + 1] == '"': cur += '"'; i += 1
                else: q = False
            else: cur += ch
        elif ch == '"': q = True
        elif ch == sep: row.append(cur); cur = ""
        elif ch in "\r\n":
            if ch == "\r" and i + 1 < len(txt) and txt[i + 1] == "\n": i += 1
            row.append(cur); cur = ""
            if "".join(row).strip(): rows.append(row)
            row = []
        else: cur += ch
        i += 1
    row.append(cur)
    if "".join(row).strip(): rows.append(row)
    return rows
print("== NEXO_Fornecedores.csv")
rows = parse_csv(open(os.path.join(R, "NEXO_Fornecedores.csv"), encoding="utf-8").read())
h = [x.strip().lower() for x in rows[0]]
ix = {k: h.index(k) for k in ("nome", "cnpj", "email", "categoria")}
ix["descricao"] = next(i for i, x in enumerate(h) if x.startswith("descricao"))
F = [{k: rows[j][v].strip() if v < len(rows[j]) else "" for k, v in ix.items()} for j in range(1, len(rows))]
taxa("fornecedores", F, ["nome", "cnpj", "email", "categoria", "descricao"])
for n, f in enumerate(F, start=2):
    d = " ".join(f["descricao"].split())
    if not (len(d) >= 15 and len(d.split()) >= 3): falha("linha %d descricao invalida" % n)
    if len(re.sub(r"\D", "", f["cnpj"])) != 14: falha("linha %d CNPJ invalido" % n)
    if "@" not in f["email"]: falha("linha %d e-mail invalido" % n)
    if f["categoria"] not in OFICIAIS: falha("linha %d categoria fora da lista: %s" % (n, f["categoria"]))
print("  lotes de 40 que a tela vai enviar:", (len(F) + 39) // 40, "| por categoria:", dict(collections.Counter(f["categoria"] for f in F)))
nomes = set(f["nome"] for f in F)
sem = sorted(set(r["fornecedor_padrao"] for r in todos) - nomes)
if sem: falha("fornecedor_padrao do catalogo que nao existe na planilha de fornecedores: %s" % sem[:5])
print("  fornecedor_padrao do catalogo presentes na base:", len(set(r["fornecedor_padrao"] for r in todos)) - len(sem), "de", len(set(r["fornecedor_padrao"] for r in todos)))

# ---------- Centros de custo (lerCSVCentros + PARSE_ImportarCentrosCusto)
print("== NEXO_Centros_de_Custo.csv")
rows = parse_csv(open(os.path.join(R, "NEXO_Centros_de_Custo.csv"), encoding="utf-8").read())
h = [x.strip().lower() for x in rows[0]]
for k in ("codigo", "descricao"):
    if k not in h: falha("centros sem coluna %s" % k)
C = [{k: (r[h.index(k)] if h.index(k) < len(r) else "").strip() for k in ("empresa", "unidade", "codigo", "descricao", "pai", "ativo")} for r in rows[1:]]
taxa("cc", C, ["empresa", "unidade", "codigo", "descricao", "pai", "ativo"])
cods = [c["codigo"].lower() for c in C]
if len(set(cods)) != len(cods): falha("centros com codigo duplicado")
for c in C:
    if c["pai"] and c["pai"].lower() not in cods: falha("pai inexistente: %s -> %s" % (c["codigo"], c["pai"]))
raizes = [c["codigo"] for c in C if not c["pai"]]
print("  raizes (sem pai, esperado):", raizes, "| inativos:", [c["codigo"] for c in C if c["ativo"] == "N"])
print("  payload estimado:", len(json.dumps({"acao": "ImportarCentrosCusto", "linhas": C}, ensure_ascii=False)), "bytes (limite ~150 KB)")

print("\nRESULTADO:", "OK - nenhuma falha" if not erros else "%d falha(s)" % len(erros))
sys.exit(1 if erros else 0)
