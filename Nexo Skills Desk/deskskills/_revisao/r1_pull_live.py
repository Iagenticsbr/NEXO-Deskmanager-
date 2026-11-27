"""R1: leitura (somente GET/POST de leitura) do estado vivo do 8238 para base do redesenho. Nao grava nada."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import _lzss

d, f, t = dd.pull("8238")
by = {b["name"]: b for b in f["config"]}
print([b["name"] for b in f["config"]])
c = next(c for c in f["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
h = _lzss.decode_template(c["value"])
open("live/8238_form_template_live_0810.html", "w", encoding="utf-8").write(h)
open("live/8238_PARSE_App_0810.py.txt", "w", encoding="utf-8").write(by["PARSE_App"]["jsonata"])
open("live/8238_PARSE_MiniApp_0810.py.txt", "w", encoding="utf-8").write(by["PARSE_MiniApp"]["jsonata"])
open("live/8238_shell_live_0810.html", "w", encoding="utf-8").write(by["PARSE_External_MiniApp"]["jsonata"])
print(len(h), len(by["PARSE_App"]["jsonata"]), len(by["PARSE_MiniApp"]["jsonata"]), len(by["PARSE_External_MiniApp"]["jsonata"]))
print("template == snapshot:", h == open("live/8238_form_template_new.html", encoding="utf-8").read())
print("shell == local:", by["PARSE_External_MiniApp"]["jsonata"] == open("shell_v3.html", encoding="utf-8").read())
print("consts:", [c["key"] for c in f["constants"]])
