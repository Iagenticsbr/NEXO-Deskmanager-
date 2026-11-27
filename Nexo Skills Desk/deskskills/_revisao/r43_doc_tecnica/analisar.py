# -*- coding: utf-8 -*-
"""Analise estatica (local) do codigo salvo em src/ -> analise.json. Por Maestro e por acao:
perfil exigido (guard), tables lidas/gravadas, eventos (Campo27) e chaves (Campo26) gravados, APIs do Desk,
IA, e-mail, chamadas a outros Maestros, campos CampoNN citados."""
import os, re, json, glob, collections
AQUI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(AQUI, "src")
INV = json.load(open(os.path.join(AQUI, "inventario.json"), encoding="utf-8"))

def ler(p):
    return open(p, encoding="utf-8").read()

def analisa(code, consts=None):
    consts = consts or {}
    rd, wr = set(), set()
    for m in re.finditer(r"[\"'](PUT|DELETE|POST)[\"']\s*,\s*[\"'][^\"']*TablesMaestro%d(/lista)?[\"']\s*%\s*(\w+)", code):
        n = int(m.group(3)) if m.group(3).isdigit() else consts.get(m.group(3))
        if n is None: continue
        (rd if (m.group(1) == "POST") else wr).add(n)
    for m in re.finditer(r"TablesMaestro%d/lista[\"']\s*%\s*(\w+)", code):
        n = int(m.group(1)) if m.group(1).isdigit() else consts.get(m.group(1))
        if n is not None: rd.add(n)
    for m in re.finditer(r"TablesMaestro(\d+)", code): rd.add(int(m.group(1)))
    for m in re.finditer(r"_rows\(\s*(?:H\s*,\s*)?(\d+)", code): rd.add(int(m.group(1)))
    for m in re.finditer(r"_lst\(\s*(?:\w+\s*,\s*)?(\d+)", code): rd.add(int(m.group(1)))
    for m in re.finditer(r"_put(\d+)\(", code): wr.add(int(m.group(1)))
    for m in re.finditer(r"_put\(\s*(?:H\s*,\s*)?(\d+)", code): wr.add(int(m.group(1)))
    for m in re.finditer(r"requests\.(?:put|delete)\(\s*[^,)]*?TablesMaestro(\d+)", code): wr.add(int(m.group(1)))
    for m in re.finditer(r"(\w+)\s*=\s*[\"'][^\"']*TablesMaestro(\d+)[\"']", code):
        var, n = m.group(1), int(m.group(2))
        if re.search(r"requests\.(?:put|delete)\(\s*%s\b" % re.escape(var), code): wr.add(n)
    if "table_save(" in code: wr.add(1)
    eventos = sorted(set(re.findall(r'"Campo27"\s*:\s*"([A-Za-z][\w ]{2,40})"', code)))
    prefixos = sorted(set(re.findall(r'"Campo26"\s*:\s*"([A-Z]{2,15}:)"', code)) | set(re.findall(r'"([A-Z]{3,12}:)"\s*\+', code)))
    guard = sorted(set(re.findall(r"_nx_guard\(\s*memoria\s*,\s*['\"](\w+)['\"]", code)))
    apis = sorted(set(re.findall(r'["\'/](Usuarios|Clientes|Operadores|ChamadosSuporte|Chamados|Departamentos|Locais|CentroCusto|AutoCategorias|Interacoes|Login/autenticar|Notificacoes)(?:/\w+)?["\']', code)))
    ia = bool(re.search(r"ai\.prompt|Prompt_IA|deskmanager\.ai", code))
    email = bool(re.search(r"smtplib|sendmail|send_message|SMTP_SSL|starttls|\"method\"\s*:\s*\"smtp\"|HTTP_Email|HTTP_Aviso|HTTP_Enviar", code))
    chama = sorted(set(int(x) for x in re.findall(r"token=iagentics\.(\d+)\.", code)))
    campos = sorted(set(int(x) for x in re.findall(r"Campo(\d{2})\b", code)))
    return {"le": sorted(rd), "grava": sorted(wr), "eventos": eventos, "prefixos": prefixos, "guard": guard,
            "apis": apis, "ia": ia, "email": email, "chama": chama, "campos": campos}

out = {}
for d in sorted(glob.glob(S + "\\*")):
    ch = os.path.basename(d)
    arqs = {os.path.basename(p)[:-4]: ler(p) for p in glob.glob(d + "\\*.txt") if not p.endswith("_tree.txt")}
    tudo = "\n".join(arqs.values())
    consts = {k: int(v) for k, v in re.findall(r"^\s*(\w*TID\w*)\s*=\s*(\d+)", tudo, re.M)}
    m = {"nome": INV["maestros"][ch]["nome"], "geral": analisa(tudo, consts), "acoes": {}, "blocos": sorted(arqs)}
    cases = [k for k in arqs if k.startswith("CASE_")]
    if cases:
        for c in cases:
            a = c[5:]
            try: val = re.search(r'["\']([^"\']+)["\']\s*\)?\s*$', json.loads(arqs[c]).get("statement", "")).group(1)
            except Exception: val = a
            rel = [k for k in arqs if k.endswith("_" + a) or k == "PARSE_" + a or a in k]
            code = "\n".join(arqs[k] for k in rel if not k.startswith("CASE_"))
            m["acoes"][val] = dict(analisa(code, consts), blocos=rel)
    else:
        for main in arqs.values():
            for mm in re.finditer(r'(?:caso|acao|case|op|_acao)\s*==\s*["\']([\w ]{2,40})["\']\s*:\s*return\s+(\w+)\(', main):
                val, fn = mm.group(1), mm.group(2)
                b = re.search(r"\n(\s*)def %s\(.*?(?=\n\1def |\Z)" % fn, main, re.S)
                m["acoes"][val] = dict(analisa(b.group(0) if b else "", consts), blocos=[fn])
            for val in sorted(set(re.findall(r'(?:acao|case|op)\s*==\s*["\']([\w ]{2,40})["\']', main)) | set(re.findall(r'["\'](\w{3,40})["\']\s*:\s*(?:a_\w+|do_\w+)', main))):
                    m["acoes"].setdefault(val, {"blocos": ["(roteador unico)"]})
    out[ch] = m
json.dump(out, open(os.path.join(AQUI, "analise.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for ch, m in out.items():
    print(ch, m["nome"], "| acoes:", len(m["acoes"]), "| le", m["geral"]["le"], "| grava", m["geral"]["grava"])
