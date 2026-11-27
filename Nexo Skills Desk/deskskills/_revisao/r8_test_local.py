"""Executa localmente o MiaAgente contra dados vivos (somente leitura; usa a IA real)."""
import sys, json, time, hmac, hashlib, base64, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r8_agent_backend as r8

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
ME = MASTERS.split(",")[0].strip()


def sign(email, nome):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


def ask(q, email=ME, nome="Ronaldo Bueno", **extra):
    b = {"pergunta": q, "ctx": sign(email, nome), "op": "4", "tela": {"id": "home", "titulo": "Inicio"}, "telas": [{"id": "rc", "t": "Abrir RC"}, {"id": "rfq", "t": "Cotacoes"}, {"id": "spend", "t": "Spend"}]}
    b.update(extra)
    mem = {"BEGIN_init": b, "PARSE_Config28": {"nx_secret": SECRET, "nx_masters": MASTERS}, "PARSE_Authorization": {"Authorization": tok}}
    g = {"memoria": mem}
    t0 = time.time()
    exec(r8.AGENTE.split("\n", 1)[1], g)
    r = g["resultado"]
    j = json.loads(r.get("agente_json") or "{}") if r.get("ok") == "S" else {}
    print("\n>>> %s  [%.1fs ok=%s erro=%s ia=%s ferramentas=%s]" % (q, time.time() - t0, r.get("ok"), r.get("erro"), j.get("ia"), j.get("ferramentas")))
    print("RESP:", (j.get("resposta") or "")[:500].replace("\n", " | "))
    for bl in j.get("blocos", []):
        print("  bloco:", bl.get("tipo"), {k: (v if not isinstance(v, (list, dict)) else "<%s %d>" % (type(v).__name__, len(v))) for k, v in bl.items() if k not in ("tipo",)})
    return j


perguntas = sys.argv[1:] or [
    "me mostre um grafico do gasto por categoria",
    "liste as RCs em aprovacao",
    "quero comprar 10 cadeiras de escritorio para o setor de TI, urgente, para dia 25/10",
    "qual o status da cotacao da RC RC-7995F1FA62F64704-01?",
    "gere um grafico de linha com o valor solicitado por mes",
    "quais fornecedores receberam mais OCs?",
    "qual a capital da Franca?",
]
for q in perguntas:
    ask(q)
# preencher formulario aberto
ask("troque a quantidade para 25 e coloque urgencia alta", form={"tipo": "Uso e Consumo", "itens": [{"item": "Caneta azul", "quantidade": "10", "unidade": "UN", "valor": "5,00"}], "urgencia": "baixa"}, tela={"id": "rc", "titulo": "Abrir RC"})
# escopo: usuario sem perfil so ve as proprias
j = ask("liste todas as RCs", email="sem.perfil.teste@example.com", nome="Rodrigo Bueno")
