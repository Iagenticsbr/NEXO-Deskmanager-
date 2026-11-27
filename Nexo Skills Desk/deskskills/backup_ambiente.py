# -*- coding: utf-8 -*-
"""Backup (SO LEITURA) de todos os Maestros e Tables de um ambiente Desk Manager.

Uso:  python backup_ambiente.py <amb> [<amb> ...]     (amb = iagentics | hmg | nome do .env.<nome>)
Saida: <raiz>/backups_desk/<prefixo>-<AAAAMMDDTHHMMSS>/
         manifest.json                       resumo, contagens e avisos
         maestros/<chave>-<nome>.json        resposta completa de POST /Maestro (TMaestro com Fluxo, Token, constantes...)
         tables/<NNN>-<titulo>.json          estrutura (POST /TablesCMaestro) + registros (TablesMaestroN/lista)
ATENCAO: os arquivos contem segredos (constantes CST_*, SMTP, cadastro do Nexo Manager). Nao versionar nem compartilhar.
"""
import sys, os, re, json, time, datetime, requests
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "_revisao"))
from r23_env import Amb

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups_desk")


def nome_arq(s):
    s = re.sub(r"[^\w\-]+", "_", str(s or ""), flags=re.UNICODE).strip("_")
    return s[:60] or "sem_nome"


def gravar(caminho, obj):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def lista_completa(A, caminho):
    """Une ordenacoes asc/desc (a lista do Painel pagina em 15) e confere com o total informado."""
    vistos, total = {}, 0
    for ativo in ("1", ""):
        for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}]):
            r = A.post(caminho + "/lista", {"Pesquisa": "", "Ativo": ativo, "Ordem": o}, App="Panel", Mobile="false")
            for x in r.get("root") or []:
                vistos.setdefault(str(x.get("Chave")), x)
            total = max(total, int(r.get("total") or 0))
    return sorted(vistos.values(), key=lambda x: int(x["Chave"])), total


def backup(amb):
    A = Amb(amb); A.login()
    ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    pasta = os.path.join(RAIZ, "%s-%s" % (A.prefixo, ts))
    os.makedirs(os.path.join(pasta, "maestros")); os.makedirs(os.path.join(pasta, "tables"))
    man = {"ambiente": A.prefixo, "gerado_em": datetime.datetime.now().isoformat(timespec="seconds"),
           "maestros": [], "tables": [], "avisos": []}

    ms, total_m = lista_completa(A, "/Maestro")
    if len(ms) < total_m:
        man["avisos"].append("Lista de Maestros incompleta: %d de %d" % (len(ms), total_m))
    for m in ms:
        ch = str(m["Chave"])
        d = None
        for tent in range(4):
            try:
                d = A.post("/Maestro", {"Chave": ch}, Origem="Construtor", App="Ticket"); break
            except Exception as e:
                ult = str(e)[:120]; time.sleep(2 + tent * 2)
        if d is None:
            d = {"erro": "maestro nao lido: %s" % ult}
            man["avisos"].append("Maestro %s: NAO lido (%s)" % (ch, ult))
        tm = d.get("TMaestro") or {}
        try:
            blocos = len(json.loads(tm.get("Fluxo") or "{}").get("config") or [])
        except Exception:
            blocos = -1
            man["avisos"].append("Maestro %s: Fluxo nao e JSON valido" % ch)
        arq = "%s-%s.json" % (ch, nome_arq(m.get("Nome")))
        gravar(os.path.join(pasta, "maestros", arq), d)
        man["maestros"].append({"chave": ch, "nome": m.get("Nome"), "arquivo": "maestros/" + arq,
                                "blocos": blocos, "tamanho_fluxo": len(tm.get("Fluxo") or "")})
        print("  maestro", ch, "| blocos", blocos)

    tbs, total_t = lista_completa(A, "/TablesCMaestro")
    if len(tbs) < total_t:
        man["avisos"].append("Lista de Tables incompleta: %d de %d" % (len(tbs), total_t))
    H = {"Authorization": A.tok, "Content-Type": "application/json"}
    for t in tbs:
        n = int(t["Chave"])
        est = None
        for tent in range(4):
            try:
                est = A.um("/TablesCMaestro", t["Chave"]); break
            except Exception as e:
                ult = str(e)[:120]; time.sleep(2 + tent * 2)
        if est is None:
            est = {"erro": "estrutura nao lida: %s" % ult}
            man["avisos"].append("Table %d (%s): ESTRUTURA nao lida (%s)" % (n, t.get("Titulo"), ult))
        reg, info = [], {}
        try:
            r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=120).json()
        except Exception as e:
            r = {"erro": "falha HTTP: %s" % str(e)[:120]}
        if isinstance(r, dict) and "root" in r:
            reg = r.get("root") or []
            info = {"registros": len(reg), "total_informado": int(r.get("total") or 0)}
            if len(reg) < info["total_informado"]:
                man["avisos"].append("Table %d: registros incompletos (%d de %d)" % (n, len(reg), info["total_informado"]))
        else:
            info = {"registros": None, "erro_registros": (r or {}).get("erro") if isinstance(r, dict) else str(r)[:200]}
            man["avisos"].append("Table %d (%s): registros NAO lidos pela API: %s" % (n, t.get("Titulo"), info["erro_registros"]))
        arq = "%03d-%s.json" % (n, nome_arq(t.get("Titulo")))
        gravar(os.path.join(pasta, "tables", arq), {"chave": t["Chave"], "titulo": t.get("Titulo"), "estrutura": est, "registros": reg, **info})
        man["tables"].append({"chave": t["Chave"], "titulo": t.get("Titulo"), "arquivo": "tables/" + arq, **info})
        print("  table", n, "| registros", info.get("registros"))

    man["totais"] = {"maestros": len(man["maestros"]), "maestros_no_ambiente": total_m,
                     "tables": len(man["tables"]), "tables_no_ambiente": total_t,
                     "registros": sum(x.get("registros") or 0 for x in man["tables"])}
    gravar(os.path.join(pasta, "manifest.json"), man)
    return pasta, man


if __name__ == "__main__":
    os.makedirs(RAIZ, exist_ok=True)
    gi = os.path.join(RAIZ, ".gitignore")
    if not os.path.exists(gi):
        open(gi, "w").write("# backups contem segredos: nunca versionar\n*\n!.gitignore\n")
    for amb in sys.argv[1:] or ["iagentics"]:
        print("==", amb)
        pasta, man = backup(amb)
        print("OK", pasta, man["totais"])
        for a in man["avisos"]:
            print("  AVISO:", a.encode("ascii", "replace").decode())
