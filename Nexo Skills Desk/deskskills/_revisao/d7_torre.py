import sys
from dm_deploy import patch_block
import patches5
ap = "--apply" in sys.argv
patch_block("8704", "PARSE_Page_Html", patches5.patch_torre, "REV-TORRE-PG", apply=ap)
patch_block("8704", "PARSE_Resumo", patches5.patch_resumo, "REV-TORRE-RES", apply=ap)
