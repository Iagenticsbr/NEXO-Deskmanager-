"""Decodifica os campos de Config_RFQ (Table 8) procurando referencias
'Campo\\d+' proximas a 'TablesMaestro8' / cfg.get(...) nos Maestros 8195, 8495, 8451.
Grava trechos em _iag42_cfg_uso.txt.
"""
import json, glob, re

def carrega(chave):
    ps = sorted(glob.glob("backups/fase-proxima-*/maestro-%s.json" % chave))
    if not ps:
        return None
    return json.loads(json.load(open(ps[-1], encoding="utf-8"))["TMaestro"]["Fluxo"])

out = []
for chave in ["8195", "8495", "8451"]:
    f = carrega(chave)
    if not f:
        out.append("(sem backup de %s)" % chave); continue
    out.append("################ MAESTRO %s ################" % chave)
    for b in f.get("config", []):
        src = b.get("jsonata") or ""
        if not src:
            continue
        # blocos que mencionam a Table 8 (config) ou cfg.get
        if "TablesMaestro8" in src or "cfg.get(" in src or "_cfg(" in src:
            # achar todas as ocorrencias cfg.get("CampoNN") com contexto
            hits = []
            for m in re.finditer(r'cfg\.get\(\s*["\'](Campo\d+)["\']', src):
                s = m.start()
                hits.append(src[max(0, s-60): s+80].replace("\n", " "))
            if hits or "TablesMaestro8" in src:
                out.append("---- %s (%s) ----" % (b.get("name"), chave))
                for h in hits[:20]:
                    out.append("   " + h)
                out.append("")
open("_iag42_cfg_uso.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok - ver _iag42_cfg_uso.txt (%d linhas)" % len(out))
