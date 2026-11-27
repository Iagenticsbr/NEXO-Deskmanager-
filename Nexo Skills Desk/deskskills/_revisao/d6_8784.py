import sys
from dm_deploy import patch_block
import patches4
patch_block("8784", "PARSE_Page_Html", patches4.patch_8784_v2, "REV-8784-ACESSOS", apply="--apply" in sys.argv)
