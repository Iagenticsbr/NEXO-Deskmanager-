import sys
from dm_deploy import patch_block
import patches
apply = "--apply" in sys.argv
patch_block("8195", "PARSE_Page_Html", patches.patch_8195, "REV-RFQ-8195", apply=apply)
