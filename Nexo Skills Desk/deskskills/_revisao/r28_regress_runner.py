import sys, types, runpy
p = r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging\_dm_conn.py"
src = open(p, encoding="utf-8").read().replace('"..", ".env")', '"..", ".env.recuperado")')
m = types.ModuleType("_dm_conn"); m.__file__ = p; exec(compile(src, p, "exec"), m.__dict__); sys.modules["_dm_conn"] = m
sys.argv = ["regress.py"] + sys.argv[1:]
runpy.run_path(r"C:\Users\Bueno\Documents\deskskills\nexo-regressao\regress.py", run_name="__main__")
