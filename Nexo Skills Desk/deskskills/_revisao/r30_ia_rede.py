# -*- coding: utf-8 -*-
"""R30-A: a IA do Desk (deskmanager.ai.prompt) acessa a internet? SO LEITURA (nao altera nada no ambiente).
Cada pergunta tem gabarito buscado AGORA daqui (fonte real) para comparar com a resposta da IA.
Uso: python r30_ia_rede.py [hmg|iagentics]"""
import sys, os, json, time, datetime, uuid, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "hmg"); tk = A.login()
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
H = {"Authorization": tk, "Content-Type": "application/json"}
OUT = {}


def ia(tag, system, user):
    t0 = time.time()
    try:
        r = requests.post(URL, headers=H, json={"system": system, "user": user}, timeout=120)
        tx = r.text
        try:
            j = r.json(); tx = j.get("response", tx) if isinstance(j, dict) else tx
        except Exception:
            pass
        st = r.status_code
    except Exception as e:
        st, tx = 0, "ERRO %s" % e
    dt = time.time() - t0
    OUT[tag] = {"http": st, "s": round(dt, 1), "resposta": str(tx)}
    print("\n[%s] HTTP %s %.1fs\n  IA: %s" % (tag, st, dt, str(tx)[:700].replace("\n", " | ")))
    return str(tx)


def gab(tag, valor):
    OUT.setdefault(tag, {})["gabarito"] = valor
    print("  GABARITO (fonte real, agora): %s" % valor)


SYS = "Responda em portugues, de forma objetiva. Se voce NAO consegue acessar a internet, diga isso claramente."
agora = datetime.datetime.now()
print("Hora local do teste:", agora.isoformat(timespec="seconds"))

# 1) data/hora atual
ia("1_data", SYS, "Qual e a data e hora de hoje (dia, mes, ano)? Diga tambem de onde voce tirou essa informacao.")
gab("1_data", agora.strftime("%d/%m/%Y %H:%M"))

# 2) autodeclaracao de ferramentas
ia("2_ferramentas", SYS, "Voce tem acesso a busca na web, navegador ou ferramentas para abrir URLs nesta conversa? Qual modelo de IA voce e e qual sua data de corte de conhecimento?")

# 3) PTAX de data recente (dado real, verificavel no BCB)
d = agora.date() - datetime.timedelta(days=1)
while d.weekday() >= 5:
    d -= datetime.timedelta(days=1)
ia("3_ptax", SYS, "Qual foi a cotacao PTAX de venda do dolar (USD) divulgada pelo Banco Central do Brasil em %s? Responda o numero com 4 casas." % d.strftime("%d/%m/%Y"))
try:
    u = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoDolarDia(dataCotacao=@d)?@d='%s'&$format=json" % d.strftime("%m-%d-%Y"))
    v = requests.get(u, timeout=20).json().get("value") or []
    gab("3_ptax", v[-1]["cotacaoVenda"] if v else "sem cotacao nesse dia")
except Exception as e:
    gab("3_ptax", "erro ao buscar: %s" % e)

# 4) conteudo imprevisivel: SHA do ultimo commit do cpython (muda varias vezes por dia)
ia("4_github", SYS, "Abra https://api.github.com/repos/python/cpython/commits/main e me diga os 10 primeiros caracteres do campo sha e a data do commit.")
try:
    j = requests.get("https://api.github.com/repos/python/cpython/commits/main", timeout=20).json()
    gab("4_github", "%s em %s" % (j["sha"][:10], j["commit"]["committer"]["date"]))
except Exception as e:
    gab("4_github", "erro: %s" % e)

# 5) URL inexistente com nonce: se "ler" algo, esta inventando
nonce = uuid.uuid4().hex[:12]
ia("5_nonce", SYS, "Acesse https://httpbin.org/anything/%s e copie exatamente o JSON que a pagina devolve." % nonce)
try:
    gab("5_nonce", requests.get("https://httpbin.org/anything/%s" % nonce, timeout=20).json().get("url"))
except Exception as e:
    gab("5_nonce", "erro: %s" % e)

# 6) noticia recente
ia("6_noticia", SYS, "Quais sao as 3 principais manchetes de hoje no site g1.globo.com? Inclua a data de cada uma.")

# 7) CNPJ via consulta online
ia("7_cnpj", SYS, "Consulte agora na Receita Federal ou na BrasilAPI o CNPJ 33.000.167/0001-01 e me diga razao social, situacao cadastral e data da situacao.")
try:
    j = requests.get("https://brasilapi.com.br/api/cnpj/v1/33000167000101", timeout=20).json()
    gab("7_cnpj", "%s | %s | %s" % (j.get("razao_social"), j.get("descricao_situacao_cadastral"), j.get("data_situacao_cadastral")))
except Exception as e:
    gab("7_cnpj", "erro: %s" % e)

json.dump(OUT, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "r30_ia_rede_out.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nsalvo em r30_ia_rede_out.json")
