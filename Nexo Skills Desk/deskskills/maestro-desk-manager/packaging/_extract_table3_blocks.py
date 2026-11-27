"""Extrai o codigo-fonte (campo 'code' ou similar) de blocos PARSE especificos
dos Maestros, decodificado e legivel, para arquivos .txt. So leitura local.
"""
import json, os

ALVOS = {
    "8195": ("backups/IAG-42-P3-8195-20260928T175737/maestro-8195.json",
              ["PARSE_Listar", "PARSE_Dossie", "PARSE_GerarRFQ"]),
    "8495": ("backups/IAG-42-P5-8495-20260928T180757/maestro-8495.json", None),
    "8451": ("backups/IAG-42-P5-8451-20260928T180615/maestro-8451.json", None),
}

os.makedirs("_table3_map", exist_ok=True)

for chave, (path, filtro) in ALVOS.items():
    with open(path, "r", encoding="utf-8") as f:
        outer = json.load(f)
    fluxo_str = outer.get("Fluxo") or outer.get("TMaestro", {}).get("Fluxo")
    fluxo = json.loads(fluxo_str) if isinstance(fluxo_str, str) else fluxo_str
    blocos = fluxo.get("config", [])
    print("== %s == %d blocos" % (chave, len(blocos)))
    for b in blocos:
        nome = b.get("name", "?")
        if filtro and nome not in filtro:
            continue
        # tenta achar o campo de codigo (varia: 'python', 'code', 'jsonata', etc)
        for campo in ("python", "code", "script"):
            if campo in b:
                out_path = "_table3_map/%s__%s.txt" % (chave, nome)
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(b[campo])
                print("  salvo:", out_path, "(%d chars)" % len(b[campo]))
        # se nao achou campo de codigo mas o bloco menciona 'tid' ou 'TablesMaestro', salva o bloco todo
        texto = json.dumps(b, ensure_ascii=False)
        if ("tid" in texto or "TablesMaestro" in texto) and not any(c in b for c in ("python","code","script")):
            out_path = "_table3_map/%s__%s__FULL.json" % (chave, nome)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(b, f, ensure_ascii=False, indent=2)
            print("  salvo (full bloco):", out_path)
