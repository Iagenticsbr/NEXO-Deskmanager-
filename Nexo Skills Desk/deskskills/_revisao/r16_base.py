# -*- coding: utf-8 -*-
"""R16 (leitura): estado real da base de fornecedores que alimenta a sugestao por IA (Clientes com Fornecedor='S')."""
import sys, re, json, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
lista = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on"}}, timeout=120).json().get("root", [])
print("Clientes ativos:", len(lista))
forn = [c for c in lista if str(c.get("Fornecedor", "")).upper() == "S"]
print("marcados como Fornecedor (homologados):", len(forn))
print("sem e-mail:", len([c for c in forn if not str(c.get("Email", "")).strip()]))
print("\nprimeiros 15 (os unicos que a sugestao 'automatica' considera):")
for c in forn[:15]:
    print("   ", c.get("Chave"), "|", (c.get("Fantasia") or c.get("RazaoSocial") or "")[:48])
print("\nitens 16-40 (so a busca livre considera):", [str(c.get("Fantasia") or "")[:22] for c in forn[15:25]], "...")
print("\nfora da janela de 40:", max(0, len(forn) - 40), "fornecedores NUNCA chegam a IA")
# categorias nas observacoes dos 40 primeiros e de uma amostra do restante
def obs(ch):
    t = requests.post("https://api.desk.ms/Clientes", headers=H, json={"Chave": ch}, timeout=60).json().get("TCliente", {})
    return str(t.get("Observacoes", "") or "")
cats = collections.Counter()
com_cat = 0
amostra = forn[:40] + forn[-20:]
for c in amostra:
    o = obs(c.get("Chave"))
    m = re.search(r"Categoria:\s*([^\n\r]+)", o)
    if m:
        com_cat += 1
        cats[m.group(1).strip()[:30]] += 1
print("\namostra de %d fornecedores (40 primeiros + 20 ultimos): com 'Categoria:' nas observacoes = %d" % (len(amostra), com_cat))
print("categorias:", dict(cats.most_common(12)))
# nomes do ramo (todos os homologados) por palavra-chave para saber o que existe
nomes = [str(c.get("Fantasia") or c.get("RazaoSocial") or "").lower() for c in forn]
for kw in ("notebook", "inform", "tecnolog", "papel", "mov", "software", "frete", "transport", "limpeza", "manuten", "gr[aá]fic", "eventos", "hotel"):
    n = len([x for x in nomes if re.search(kw, x)])
    pos = [i for i, x in enumerate(nomes) if re.search(kw, x)]
    print("  nomes com '%s': %d  (posicoes: %s)" % (kw, n, pos[:6]))
