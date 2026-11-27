# -*- coding: utf-8 -*-
"""R19 (SO LEITURA): puxa os 16 Maestros do Nexo ao vivo e localiza todos os pontos de upload de planilha/modelo."""
import sys, os, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live")
os.makedirs(OUT, exist_ok=True)
IDS = [8784, 8731, 8704, 8684, 8657, 8653, 8557, 8495, 8474, 8451, 8286, 8276, 8238, 8197, 8195, 8162]
PAT = re.compile(r"type=['\"]?file|FileReader|readAsText|readAsArrayBuffer|XLSX\.|SheetJS|modelo[-_ ]?[a-z]*\.(csv|xlsx)|baixarModelo|Baixar modelo|download=|text/csv|Importar[A-Z][A-Za-z]*|Upload[A-Z][A-Za-z]*", re.I)
tok = None
rep = []
for k in IDS:
    try:
        d, f, tok = dd.pull(k, tok)
    except Exception as e:
        rep.append("%s ERRO pull %s" % (k, e)); continue
    json.dump(d, open(os.path.join(OUT, "%s.json" % k), "w", encoding="utf-8"), ensure_ascii=False)
    for b in f.get("config", []):
        txt = b.get("jsonata") or ""
        if not isinstance(txt, str):
            txt = json.dumps(txt, ensure_ascii=False)
        hits = sorted(set(m.group(0) for m in PAT.finditer(txt)))
        if hits:
            rep.append("%s | %s | %d bytes | %s" % (k, b["name"], len(txt), ", ".join(hits)[:400]))
open(os.path.join(OUT, "_resumo.txt"), "w", encoding="utf-8").write("\n".join(rep))
print("\n".join(rep))
