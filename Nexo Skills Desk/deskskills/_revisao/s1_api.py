import re, sys
t = open(r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\references\api-oficial.md", encoding="utf-8").read()
alvo = sys.argv[1:] or ["/ChamadosSuporte", "/Operadores", "/Grupos", "/Usuarios", "/Status", "/FormaAtendimento", "/Causas"]
for b in t.split("\n---\n"):
    m = re.search(r'"Acao": "([^"]+)"', b)
    if not m or not any(m.group(1).startswith(a) for a in alvo):
        continue
    me = re.search(r'"Metodo": "([^"]+)"', b); ti = re.search(r'"Titulo": "([^"]+)"', b); g = re.search(r'"Grupo": "([^"]+)"', b)
    rq = re.search(r'"Request": "(.*?)",\s*\n\s*"Response"', b, re.S); rs = re.search(r'"Response": "(.*?)"\s*\n\s*\}', b, re.S)
    print("==", me.group(1), m.group(1), "|", ti.group(1), "|", g.group(1) if g else "")
    print((rq.group(1) if rq else "").replace("\\r\\n", "\n").replace('\\"', '"').replace("\\t", " ")[:1500])
    print("RESP:", (rs.group(1) if rs else "").replace("\\r\\n", "\n").replace('\\"', '"')[:700])
