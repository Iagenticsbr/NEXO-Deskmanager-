import sys
from dm_deploy import patch_block
import patches6
patch_block("8784", "PARSE_Page_Html", patches6.patch_8784_v3, "REV-8784-CTX", apply="--apply" in sys.argv)
