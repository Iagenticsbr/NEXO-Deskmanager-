# -*- coding: utf-8 -*-
"""R16 (leitura): valida AO VIVO as acoes de busca/sugestao de fornecedores do 8451 (Convidar_Fornecedor NAO e chamada: envia e-mail)."""
import sys, re, json, time, base64, ssl, urllib.request, urllib.error
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
sslc = ssl.create_default_context()
h = urllib.request.urlopen(urllib.request.Request(FR["rfq"] + "&_v=3"), context=sslc, timeout=90).read().decode("utf-8", "replace")
URL = re.search(r"https://[a-z0-9]+\.lambda-url\.[a-z0-9-]+\.on\.aws/\?token=iagentics\.8451\.[A-Za-z0-9]+", h).group(0)
H = {"Authorization": tok, "Content-Type": "application/json"}
lista = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on"}}, timeout=120).json().get("root", [])
forn = [c for c in lista if str(c.get("Fornecedor", "")).upper() == "S"]
rank = {str(c["Chave"]): i for i, c in enumerate(forn)}
nome_de = {str(c["Chave"]): (c.get("Fantasia") or c.get("RazaoSocial")) for c in forn}


def call(payload, timeout=170):
    p = dict(payload)
    t0 = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST"), context=sslc, timeout=timeout)
        return json.loads(r.read().decode("utf-8", "replace")), time.time() - t0
    except urllib.error.HTTPError as e:
        return {"_http": e.code}, time.time() - t0
    except Exception as e:
        return {"_erro": str(e)[:80]}, time.time() - t0


def mostra(tag, r, dt, chave="sugestoes_json"):
    if "_http" in r or "_erro" in r:
        print("[%s] %.1fs FALHA %s" % (tag, dt, r)); return []
    try:
        lst = json.loads(r.get(chave) or "[]")
    except Exception:
        lst = []
    print("[%s] %.1fs -> %d resultado(s) %s" % (tag, dt, len(lst), ("| aviso: " + str(r.get("aviso_geral"))[:90]) if r.get("aviso_geral") else ""))
    for s in lst:
        ck = str(s.get("chave_cliente") or s.get("chave") or "")
        pos = rank.get(ck)
        existe = (ck in rank) if s.get("tipo") != "mercado" else None
        print("     %-10s chave=%-5s pos_na_base=%-5s nome=%-34s real=%-5s %s" % (s.get("tipo"), ck or "-", pos, str(s.get("nome"))[:34], existe, ("| " + str(s.get("motivo"))[:70]) if s.get("motivo") else ""))
    return lst


print("base: %d homologados (a sugestao automatica olha os 15 primeiros; a busca livre os 40 primeiros)\n" % len(forn))
casos = [("Notebook corporativo HP EliteBook i7 32GB", "TI-HARDWARE"), ("Locação de equipamento audiovisual - projetor", "SERV-MKT"), ("Cantea esferografica azul", "Administrativo e Escritorio")]
for item, cat in casos:
    r, dt = call({"acao": "Sugerir Fornecedores", "item": item, "categoria": "", "qtd": "10", "valor": "5000"})
    mostra("Sugerir auto (como o front: categoria vazia) | %s" % item[:30], r, dt)
for q in ("notebooks e equipamentos de informática", "licenças de software", "serviços de eventos e cenografia"):
    r, dt = call({"acao": "Buscar Fornecedor IA", "termos": q, "item": "", "qtd": "", "valor": ""})
    mostra("Busca IA '%s'" % q, r, dt, "resultados_json")
print("\n== busca estruturada (sem IA) ==")
for pl in ({"categoria": "TI e Tecnologia"}, {"nome": "Cloud"}, {"categoria": "LOG-EMBALAGEM"}):
    r, dt = call(dict(pl, acao="Buscar Fornecedor Cadastro"))
    if "_http" in r or "_erro" in r:
        print("[Cadastro %s] %.1fs FALHA %s" % (pl, dt, r)); continue
    lst = json.loads(r.get("resultados_json") or "[]")
    print("[Cadastro %s] %.1fs -> %d resultado(s) %s" % (pl, dt, len(lst), r.get("erro") or ""))
# consulta de CNPJ: um existente e um inexistente
det = requests.post("https://api.desk.ms/Clientes", headers=H, json={"Chave": forn[3]["Chave"]}, timeout=60).json().get("TCliente", {})
cnpj = str(det.get("Cnpj") or "")
for tag, c in (("CNPJ existente (pos 3)", cnpj), ("CNPJ inexistente", "00.000.000/0001-91")):
    r, dt = call({"acao": "Consultar CNPJ Cadastro", "cnpj": c})
    print("[%s] %.1fs -> %s" % (tag, dt, {k: (v if k == "encontrado" else "...") for k, v in r.items()}))
