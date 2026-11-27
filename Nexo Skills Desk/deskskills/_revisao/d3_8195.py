import sys
from dm_deploy import patch_block
import patches3
patch_block("8195", "PARSE_Page_Html", patches3.patch_8195_v3, "REV-RFQ3-8195", apply="--apply" in sys.argv)
