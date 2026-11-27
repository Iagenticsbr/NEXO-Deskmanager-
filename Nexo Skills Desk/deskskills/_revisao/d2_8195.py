import sys
from dm_deploy import patch_block
import patches2
apply = "--apply" in sys.argv
patch_block("8195", "PARSE_Page_Html", patches2.patch_8195_v2, "REV-RFQ2-8195", apply=apply)
