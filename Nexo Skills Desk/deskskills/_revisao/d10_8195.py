import sys
from dm_deploy import patch_block
import patches7
patch_block("8195", "PARSE_Page_Html", patches7.patch_8195_v4, "REV-8195-EUSOU", apply="--apply" in sys.argv)
