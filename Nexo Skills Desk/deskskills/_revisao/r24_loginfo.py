import sys, re, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb(sys.argv[1]); A.login()
r = requests.post(A.host + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % sys.argv[2],
                  headers={"Authorization": A.tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}).json()
for x in r["root"][:int(sys.argv[3]) if len(sys.argv) > 3 else 3]:
    u = [l for l in re.findall(r'href="([^"]+)"', x["Descricao"].replace("\\/", "/")) if "log.info" in l][0]
    print(x["Hora"], re.sub(r"\s+", " ", requests.get(u).text)[:900]); print("--")
