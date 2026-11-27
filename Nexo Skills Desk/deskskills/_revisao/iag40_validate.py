"""Valida compile de LISTAR/EDITAR do IAG-40 e aplica guard 'qualquer'."""
import sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import iag40_backend as M
import guard

for nome, code in (("LISTAR", M.LISTAR), ("EDITAR", M.EDITAR)):
    body = code.split("\n", 1)[1]
    compile(body, nome, "exec")
    print(nome, "compile OK (%d bytes)" % len(code))
    protegido = guard.proteger(code, "qualquer")
    compile(protegido.split("\n", 1)[1], nome + "_guard", "exec")
    assert "_nx_guard" in protegido
    print(nome, "guard aplicado + compile OK (%d bytes)" % len(protegido))
print("TODOS OK")
