import re, json, sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8784")
b = {x["name"]: x for x in f["config"]}
PAT = re.compile(r"_perfis|eh_master|eh_gestor|eh_comp|permiss|Apenas|so o |negar|nega\(|\"erro\"\] = |requests\.(put|delete)|TablesMaestro\d+\"", re.I)
for a in ("SolicitarAprovacaoSelecao", "SugerirAprovadorSelecao", "ListarAlcadaCompra", "ListarSelecoesParaAprovar", "DecidirAprovacaoSelecao", "EditarRC", "ListarCompradoresConfig", "ListarOperadoresDisponiveis"):
    code = b["PARSE_" + a]["jsonata"]
    # remove o bloco do guard embutido para focar na logica
    i = code.find("r = _nx_guard(")
    corpo = code[i:] if i > -1 else code
    print("\n=====", a, "(%d bytes)" % len(code), "guard embutido:", i > -1)
    n = 0
    for ln in corpo.split("\n"):
        if PAT.search(ln):
            print("   ", ln.strip()[:210]); n += 1
            if n >= 14: break
