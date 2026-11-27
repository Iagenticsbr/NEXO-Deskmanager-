import sys
from dm_deploy import patch_block, node_check
apply = "--apply" in sys.argv
shell = open("shell_new.html", encoding="utf-8").read()
assert shell.count("{{") == 2 and "token=" not in shell
patch_block("8238", "PARSE_External_MiniApp", lambda old: shell, "REV-SHELL2", apply=apply)
