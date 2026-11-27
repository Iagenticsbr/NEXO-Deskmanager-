import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging"); sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
d, f, _ = dd.pull("8238")
j = dd.bloco(f, "PARSE_App")["jsonata"]
i = j.find("/Usuarios")
print(j[i - 1500:i + 1200])
m = dd.bloco(f, "PARSE_MiniApp")["jsonata"]
print("=== MiniApp header:", repr(m[:60]))
