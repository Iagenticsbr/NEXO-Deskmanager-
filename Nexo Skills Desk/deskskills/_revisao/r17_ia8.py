# -*- coding: utf-8 -*-
"""R17: qual formato de saida a IA do Desk devolve de forma confiavel? (resposta 'null' = saida JSON invalida/longa demais)"""
import sys, json, time, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
rows = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "Observacoes": "on"}}, timeout=120).json().get("root", [])
forn = [c for c in rows if str(c.get("Fornecedor", "")).upper() == "S"]
DESC = {"TI e Tecnologia": "Vende notebooks, desktops, monitores e perifericos de informatica; licencas de software e servicos de TI", "TI-HARDWARE": "Revenda de notebooks, servidores e equipamentos de hardware",
        "LOG-EMBALAGEM": "Fabrica caixas de papelao e embalagens para transporte", "MRO-FIXACAO": "Parafusos, porcas e itens de fixacao industrial", "Marketing e Eventos": "Organiza eventos corporativos e cenografia",
        "Facilities e Infraestrutura": "Limpeza e conservacao predial", "Administrativo e Escritorio": "Papelaria, cadeiras e materiais de escritorio", "Compras - Material - Brinde/Doação": "Brindes personalizados e kits promocionais"}
sel = [c for c in forn if re.search(r"Categoria:\s*(.+)", str(c.get("Observacoes", "")))][:80]
cands = []
for c in sel[::3][:25]:
    cat = re.search(r"Categoria:\s*([^\n\r]+)", c["Observacoes"]).group(1).strip()
    cands.append((c["Chave"], (c.get("Fantasia") or "")[:40], cat, DESC.get(cat, "Fornecedor diversos")))
lines = "\n".join("%s | %s | %s" % (k, n, dsc) for k, n, cat, dsc in cands)
print("candidatos:", len(cands), "| user bytes:", len(lines))
FORMATS = {
    "F1 ids simples": ('Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido em uma linha, sem markdown: {"ids":[numeros]}', "Item: Notebook corporativo i7\nLista (id | nome | o que fornece):\n" + lines),
    "F2 id+motivo curto": ('Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido em uma linha, sem markdown e sem aspas dentro dos textos: {"r":[{"id":0,"m":"motivo em ate 8 palavras"}]}', "Item: Notebook corporativo i7\nLista (id | nome | o que fornece):\n" + lines),
    "F3 formato antigo (objetos longos)": ('Sugira ate 3 fornecedores homologados da lista. Responda SOMENTE JSON: {"sugestoes":[{"tipo":"homologado","chave_cliente":0,"nome":"","email":null,"motivo":""}]}', "Item: Notebook corporativo i7\nLista:\n" + lines),
}
for tag, (s, u) in FORMATS.items():
    res = []
    ex = ""
    for _ in range(6):
        r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=120)
        ok = '"response"' in r.text
        res.append("ok" if ok else "NULL")
        if ok:
            ex = r.text[:230].replace("\n", " ")
        time.sleep(0.5)
    print("%-36s %s | %s" % (tag, " ".join(res), ex))
