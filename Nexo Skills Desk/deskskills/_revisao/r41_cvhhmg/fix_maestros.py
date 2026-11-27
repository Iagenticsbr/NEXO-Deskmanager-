# -*- coding: utf-8 -*-
"""Corrige no cvhhmg as referencias de Table que a migracao nao traduziu:
98277: _put(H, 11 -> _put(H, 20 (OC)   |   98273: _put(H, 8 -> _put(H, 17 (Nexo_RFQ_Config). Backup antes; confere depois."""
import sys, json, re, copy
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
C = Amb("cvhhmg"); C.login()
FIX = {"98277": (11, 20, 2), "98273": (8, 17, 1)}
def troca(obj, rx, novo, cont):
    if isinstance(obj, dict):
        return {k: troca(v, rx, novo, cont) for k, v in obj.items()}
    if isinstance(obj, list):
        return [troca(v, rx, novo, cont) for v in obj]
    if isinstance(obj, str):
        s, n = rx.subn(lambda m: m.group(1) + str(novo), obj); cont[0] += n; return s
    return obj
for ch, (de, para, esperado) in FIX.items():
    d, f = C.pull(ch)
    bk = C.backup(ch, d, "FIX-TABLEREF")
    rx = re.compile(r"(_put\(\s*H\s*,\s*)%d(?!\d)" % de)
    cont = [0]
    f2 = troca(copy.deepcopy(f), rx, para, cont)
    print(ch, "ocorrencias trocadas:", cont[0], "(esperado %d) | backup: %s" % (esperado, bk))
    if cont[0] != esperado:
        print("  ABORTADO: contagem diferente"); continue
    C.put_fluxo(ch, f2)
    d3, f3 = C.pull(ch)
    s = json.dumps(f3, ensure_ascii=False)
    print("  depois: _put(H, %d)=%d  _put(H, %d)=%d" % (de, len(re.findall(r"_put\(\s*H\s*,\s*%d(?!\d)" % de, s)), para, len(re.findall(r"_put\(\s*H\s*,\s*%d(?!\d)" % para, s))))
