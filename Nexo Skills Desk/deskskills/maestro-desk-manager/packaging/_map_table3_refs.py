"""Mapeia todas as referencias a Table 3 (TablesMaestro3 / 000003) dentro do
campo Fluxo (JSON aninhado) dos Maestros 8195, 8495, 8451, usando os backups
mais recentes em disco. NAO faz nenhuma chamada de rede.
"""
import json, re, glob, os

ALVOS = {
    "8195": "backups/IAG-42-P3-8195-20260928T175737/maestro-8195.json",
    "8495": "backups/IAG-42-P5-8495-20260928T180757/maestro-8495.json",
    "8451": "backups/IAG-42-P5-8451-20260928T180615/maestro-8451.json",
}

PADRAO = re.compile(r"TablesMaestro\w*|000003|CST_[A-Z_]*TABLE\w*|RFQ_Compras|Nexo_RFQ_Compras")

for chave, path in ALVOS.items():
    with open(path, "r", encoding="utf-8") as f:
        outer = json.load(f)
    fluxo_str = outer.get("Fluxo") or outer.get("TMaestro", {}).get("Fluxo")
    if not fluxo_str:
        print("== %s == SEM CAMPO Fluxo (chaves: %s)" % (chave, list(outer.keys())))
        continue
    fluxo = json.loads(fluxo_str) if isinstance(fluxo_str, str) else fluxo_str
    blocos = fluxo.get("config", [])
    print("== Maestro %s == %d blocos" % (chave, len(blocos)))
    achou = False
    for b in blocos:
        nome = b.get("name", "?")
        texto = json.dumps(b, ensure_ascii=False)
        # procura definicoes de tid (variavel usada no % tid) e chamadas com 3
        for m in re.finditer(r"tid\s*=\s*3\b|TID_RFQ\s*=\s*3\b|tid3\s*=\s*3\b|_(?:listar|gravar)\w*\(\s*H\s*,\s*3\s*,", texto):
            achou = True
            ini = max(0, m.start() - 100)
            fim = min(len(texto), m.end() + 100)
            print("  [%s] TID=3 >>> ...%s..." % (nome, texto[ini:fim].replace("\\n"," ")))
        for m in PADRAO.finditer(texto):
            achou = True
    if not achou:
        print("  (nenhuma referencia direta encontrada nos blocos)")
    print()
