# -*- coding: utf-8 -*-
"""R38 (SO LEITURA): ultimas execucoes do 8923 -> acao, prefixo de destino e erro. Mascara tokens/chaves."""
import sys, re, os, json, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb
A = amb("iagentics")
r = requests.post(A.host + "/Logs/lista", data="Chave=8923&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel",
                  headers={"Authorization": A.tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}).json()
def mask(s):
    s = re.sub(r'("(?:token|ticket|chave_operador|chave_ambiente|Authorization|access_token)"\s*:\s*")[^"]+', r'\1***', s)
    return re.sub(r"[a-f0-9]{32,}", "***", s)
for x in (r.get("root") or [])[:15]:
    desc = (x.get("Descricao") or "").replace("\\/", "/")
    links = re.findall(r'href="([^"]+)"', desc)
    req = [l for l in links if "request.info" in l]; log = [l for l in links if "log.info" in l]
    ri = requests.get(req[0], timeout=20).text if req else ""
    li = requests.get(log[0], timeout=20).text if log else ""
    acao = re.search(r'"acao"\s*:\s*"([^"]+)"', ri); pref = re.findall(r'"prefixo(?:_destino)?"\s*:\s*"([^"]+)"', ri)
    err = re.findall(r'(Falha[^"\\]{0,160}|Login ou Senha[^"\\]{0,40}|erro[^\n]{0,160})', li)[:2]
    print(x.get("Data"), x.get("Hora"), "| acao:", acao.group(1) if acao else "?", "| prefixos:", sorted(set(pref)), "|", mask(" / ".join(err))[:300])
