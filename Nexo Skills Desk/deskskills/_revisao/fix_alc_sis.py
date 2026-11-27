import sys
from dm_deploy import patch_block


def patch(h):
    a = "if(status.indexOf('aprovado')>-1 || status.indexOf('reprovado')>-1) return false;"
    assert h.count(a) == 1
    return h.replace(a, "if(status.indexOf('aprovado')>-1 || status.indexOf('reprovado')>-1 || status==='sistema' || String(c.Campo26||'').indexOf('SISTEMA-')===0) return false;")


patch_block("8162", "PARSE_Page_Html", patch, "REV-ALC-SIS", apply="--apply" in sys.argv)
