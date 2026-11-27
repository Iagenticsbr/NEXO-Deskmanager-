import sys
from dm_deploy import patch_block
import patches
apply = "--apply" in sys.argv
patch_block("8162", "PARSE_Page_Html", lambda h: patches.add_shim(patches.troca_logo(h, w=28, h=20, fs=15, n=62)), "REV-LOGO-8162", apply=apply)
patch_block("8197", "PARSE_Page_Html", lambda h: patches.add_shim(patches.troca_logo(h, w=28, h=20, fs=15, n=97)), "REV-LOGO-8197", apply=apply)
patch_block("8276", "PARSE_Page_Html", lambda h: patches.add_shim(patches.troca_logo(h, w=26, h=19, fs=14, n=76)), "REV-LOGO-8276", apply=apply)
patch_block("8784", "PARSE_Page_Html", lambda h: patches.add_shim(h), "REV-SHIM-8784", apply=apply)
patch_block("8704", "PARSE_Page_Html", lambda h: patches.add_shim(h), "REV-SHIM-8704", apply=apply)
