"""Salva a casca e o formulario PUBLICADOS (8238) em arquivos, para o teste --live."""
import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import _lzss
d, f, t = dd.pull("8238")
by = {b["name"]: b for b in f["config"]}
open("live/8238_shell_pub.html", "w", encoding="utf-8").write(by["PARSE_External_MiniApp"]["jsonata"])
c = next(x for x in f["constants"] if x["key"] == "CST_FORM_TEMPLATE_LZSS")
open("live/8238_form_pub.html", "w", encoding="utf-8").write(_lzss.decode_template(c["value"]))
print("ok", len(by["PARSE_External_MiniApp"]["jsonata"]))
