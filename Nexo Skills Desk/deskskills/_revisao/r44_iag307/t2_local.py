# -*- coding: utf-8 -*-
"""Task 2-6 (local): roda src/PARSE_ParecerTecnico.py contra uma API Desk simulada em memoria.
Cobre: guard (sem ctx, forjado, expirado, segredo errado), dono x outro requisitante, Compras x solicitante,
escopo de categoria, solicitar idempotente, salvar/reabrir, fornecedor invalido, anexo (tipo, tamanho, dono),
devolver (3 resultados, comentario obrigatorio, segundo envio recusado), novo ciclo, listar, consultar.
Tambem confere as travas da plataforma no codigo ({{, palavras proibidas, cp1252)."""
import base64, hashlib, hmac, json, os, sys, time, types

AQUI = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(AQUI, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()
SEC = "nxk_teste_local"
RES = []


def ok(nome, cond, det=""):
    RES.append((nome, bool(cond)))
    print(("[PASS] " if cond else "[FAIL] ") + nome + ((" -> " + str(det)[:200]) if det else ""))


# ---------------------------------------------------------------- travas da plataforma
for p in ("{{", "exec(", "eval(", "importlib", "__import__", "subprocess", "statistics", "pickle", "marshal"):
    ok("codigo sem '%s'" % p, p not in SRC)
try:
    SRC.encode("cp1252")
    ok("codigo codificavel em cp1252", True)
except UnicodeEncodeError as e:
    ok("codigo codificavel em cp1252", False, e)
ok("codigo comeca com #python,resultado!", SRC.startswith("#python,resultado!"))
compile(SRC, "PARSE_ParecerTecnico", "exec")
ok("compila", True)


# ---------------------------------------------------------------- API simulada
class Resp:
    def __init__(self, obj, code=200):
        self.status_code = code
        self._o = obj
        self.text = json.dumps(obj)

    def json(self):
        return self._o


DB = {}
FILES = {}
SEQ = [1000]
MAILS = []


def _tab(url):
    return int(url.split("TablesMaestro")[1].split("/")[0])


def post(url, headers=None, json=None, timeout=None):
    if url.startswith("https://files.desk.ms/v1/lista"):
        return Resp({"root": [{"name": n, "urltmp": "https://tmp/" + n} for n in FILES.get((json["tables"], str(json["codtable"])), [])]})
    if url.endswith("/lista"):
        q = str(json.get("Pesquisa") or "")
        rows = [dict(r) for r in DB.get(_tab(url), {}).values()]
        if q:
            rows = [r for r in rows if any(q in str(v) for v in r.values())]
        return Resp({"root": rows, "total": len(rows)})
    raise AssertionError("POST inesperado " + url)


def put(url, headers=None, json=None, timeout=None):
    if url.startswith("https://files.desk.ms/v1/enviar"):
        FILES.setdefault((json["tables"], str(json["codtable"])), []).append(json["name"])
        return Resp({"ok": True})
    row = dict(json["TTableMaestro"])
    t = DB.setdefault(_tab(url), {})
    if not row.get("Chave"):
        SEQ[0] += 1
        row["Chave"] = SEQ[0]
    t[int(row["Chave"])] = row
    return Resp({"Chave": row["Chave"]})


fake = types.ModuleType("requests")
fake.post, fake.put = post, put
sys.modules["requests"] = fake


class FakeSMTP:
    def __init__(self, *a, **k):
        pass

    def starttls(self):
        pass

    def login(self, *a):
        pass

    def sendmail(self, frm, to, msg):
        MAILS.append((frm, to))

    def quit(self):
        pass


import smtplib  # noqa: E402
smtplib.SMTP = FakeSMTP


def sign(email, nome="Teste", ttl=3600, secret=SEC):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(secret.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def run(payload):
    g = {"memoria": {"BEGIN_init": dict(payload, acao="ParecerTecnico"), "PARSE_Config28": {"nx_secret": SEC, "nx_masters": "master@x.com"},
                     "PARSE_Authorization": {"Authorization": "tok"}}}
    code = compile(SRC, "PARSE_ParecerTecnico", "exec")
    runner = getattr(__builtins__, "exec", None) or __builtins__["exec"]
    runner(code, g)
    r = g["resultado"]
    r["_d"] = json.loads(r.get("dados_json") or "{}") if r.get("dados_json") else {}
    return r


def seed():
    DB.clear(); FILES.clear(); MAILS.clear()
    put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "PERFIL:comp@x.com", "Campo27": "PerfilAcesso", "Campo29": "2026-01-01 00:00:00", "Campo31": json.dumps({"perfis": ["comprador"], "ativo": "S"})}})
    put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "PERFIL:compti@x.com", "Campo27": "PerfilAcesso", "Campo29": "2026-01-01 00:00:00", "Campo31": json.dumps({"perfis": ["comprador"], "ativo": "S"})}})
    put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "COMP:77", "Campo27": "CompradorConfig", "Campo29": "2026-01-01 00:00:00", "Campo31": json.dumps({"email": "compti@x.com", "categorias": [{"categoria": "Facilities"}], "ativo": "S"})}})
    put("x/TablesMaestro26", json={"TTableMaestro": {"Campo26": "RC-T-01", "Campo27": "RFQ-T-01", "Campo28": "Notebook", "Campo29": "2", "Campo33": "Aprovado", "Campo34": "Req Um", "Campo38": "TI e Tecnologia", "Campo52": "req@x.com"}})
    put("x/TablesMaestro26", json={"TTableMaestro": {"Campo26": "RC-S-01", "Campo27": "RFQ-S-01", "Campo28": "Cadeira", "Campo33": "Aprovado", "Campo34": "Req Um", "Campo38": "TI e Tecnologia", "Campo52": "req@x.com"}})
    put("x/TablesMaestro1", json={"TTableMaestro": {"Campo26": "RC-T-01", "Campo51": "req@x.com", "Campo32": "Req Um"}})
    put("x/TablesMaestro7", json={"TTableMaestro": {"Campo26": "RFQ-T-01", "Campo28": "Forn A", "Campo34": "100.50", "Campo29": "10", "Campo33": "Enviada"}})
    put("x/TablesMaestro7", json={"TTableMaestro": {"Campo26": "RFQ-T", "Campo28": "Forn B (pacote)", "Campo34": "90", "Campo33": "Enviada"}})


seed()
REQ, OUT, COMP, MST, COMPTI = sign("req@x.com", "Req Um"), sign("outro@x.com"), sign("comp@x.com", "Comp"), sign("master@x.com", "Master"), sign("compti@x.com")

# ---------------------------------------------------------------- guard
for nome, c in (("sem ctx", ""), ("forjado", REQ + "x"), ("expirado", sign("req@x.com", ttl=-10)), ("segredo errado", sign("req@x.com", secret="outro"))):
    r = run({"op": "listar", "ctx": c})
    ok("guard nega %s" % nome, r["ok"] == "N" and "Sessao" in r["erro"], r["erro"])

# ---------------------------------------------------------------- compras
r = run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("solicitante comum NAO solicita parecer", r["ok"] == "N" and "permiss" in r["erro"], r["erro"])
r = run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "ctx": COMPTI})
ok("comprador de outra categoria NAO ve a RFQ", r["ok"] == "N" and "nao encontrada" in r["erro"], r["erro"])
r = run({"op": "solicitar", "chaveRFQ": "RFQ-S-01", "ctx": COMP})
ok("RFQ sem propostas recusa solicitacao", r["ok"] == "N" and "propostas" in r["erro"], r["erro"])
r = run({"op": "solicitar", "chaveRFQ": "RFQ-NAO-EXISTE", "ctx": COMP})
ok("RFQ inexistente", r["ok"] == "N" and "nao encontrada" in r["erro"], r["erro"])
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("abrir antes de solicitar e negado", r["ok"] == "N" and "acesso" in r["erro"], r["erro"])
r = run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "mensagem": "Avalie <b>o desempenho</b>", "ambiente": "iagenticshmg", "ctx": COMP})
ok("comprador solicita (sem SMTP = simulado)", r["ok"] == "S" and r["_d"]["ciclo"] == 1 and r["_d"]["notificacao"] == "simulado" and r["_d"]["requisitante_email"] == "req@x.com", r)
ev = [x for x in DB[21].values() if x["Campo27"] == "ParecerSolicitado"]
ok("evento ParecerSolicitado gravado na T21 sem '<'", len(ev) == 1 and "<" not in ev[0]["Campo31"] and json.loads(ev[0]["Campo31"])["mensagem"].startswith("Avalie <b>"))
r = run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "ctx": MST})
ok("solicitar de novo enquanto pendente e idempotente", r["ok"] == "S" and r["_d"]["ja_pendente"] == "S" and len([x for x in DB[21].values() if x["Campo27"] == "ParecerSolicitado"]) == 1)
r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
ok("consultar pendente nao expoe rascunho", r["ok"] == "S" and r["_d"]["status"] == "pendente" and "geral" not in r["_d"], r["_d"])
r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("requisitante NAO usa consultar de Compras", r["ok"] == "N")

# ---------------------------------------------------------------- requisitante
r = run({"op": "listar", "ctx": REQ})
ok("listar do requisitante mostra 1 pendente", r["ok"] == "S" and r["_d"]["pendentes"] == 1 and r["_d"]["pareceres"][0]["rfq"] == "RFQ-T-01", r["_d"])
r = run({"op": "listar", "ctx": OUT})
ok("listar de outro usuario vem vazio", r["ok"] == "S" and r["_d"]["pareceres"] == [])
for opx in ("abrir", "salvar", "anexar", "devolver"):
    r = run({"op": opx, "chaveRFQ": "RFQ-T-01", "ctx": OUT, "resultado": "aprovado", "nome": "a.pdf", "base64": "QUJD"})
    ok("outro usuario NAO faz '%s'" % opx, r["ok"] == "N" and "acesso" in r["erro"], r["erro"])
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
props = r["_d"].get("propostas", [])
ok("dono abre e ve as 2 propostas (item e pacote) com preco", r["ok"] == "S" and len(props) == 2 and props[0]["preco"] == "100.50", [p["fornecedor"] for p in props])
pa, pb = props[0]["chave"], props[1]["chave"]
r = run({"op": "salvar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "geral": "Ok no geral", "forn": {pa: {"comentario": "Atende"}, "99999": {"comentario": "intruso"}}})
ok("salvar rascunho ignora fornecedor de fora", r["ok"] == "S" and r["_d"]["fornecedores_comentados"] == 1, r)
r = run({"op": "salvar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "geral": "Ok no geral v2", "forn": {pa: {"comentario": "Atende"}, pb: {"comentario": "Prazo longo"}}})
n_ras = len([x for x in DB[21].values() if x["Campo27"] == "ParecerRascunho"])
ok("salvar de novo atualiza o mesmo rascunho", r["ok"] == "S" and n_ras == 1, n_ras)
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("reabrir traz o rascunho", r["_d"]["parecer"]["geral"] == "Ok no geral v2" and set(r["_d"]["parecer"]["forn"]) == {pa, pb})
pdf = base64.b64encode(b"%PDF-1.4 laudo").decode()
r = run({"op": "anexar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "alvo": pa, "nome": "Laudo técnico.pdf", "tipo": "application/pdf", "base64": "data:application/pdf;base64," + pdf})
ok("anexar laudo por fornecedor", r["ok"] == "S" and len(r["_d"]["anexos"]) == 1 and r["_d"]["anexos"][0]["alvo"] == pa, r)
r = run({"op": "anexar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "alvo": "GERAL", "nome": "espec.docx", "base64": pdf})
ok("anexar especificacao geral", r["ok"] == "S" and len(r["_d"]["anexos"]) == 2)
r = run({"op": "anexar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "alvo": "GERAL", "nome": "virus.exe", "base64": pdf})
ok("tipo .exe recusado", r["ok"] == "N" and "Tipo" in r["erro"], r["erro"])
r = run({"op": "anexar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "alvo": "GERAL", "nome": "grande.pdf", "base64": base64.b64encode(b"x" * (3 * 1024 * 1024 + 10)).decode()})
ok("arquivo > 3 MB recusado", r["ok"] == "N" and "3 MB" in r["erro"], r["erro"])
r = run({"op": "anexar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "alvo": "123", "nome": "a.pdf", "base64": pdf})
ok("anexo para fornecedor de fora recusado", r["ok"] == "N" and "Fornecedor" in r["erro"], r["erro"])
FILES[("TablesMaestro1", "1006")].append("anexo-da-RC-original.pdf")
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("anexos do parecer nao misturam anexos da RC", len(r["_d"]["anexos"]) == 2, r["_d"]["anexos"])
# remover anexo (exclusao logica: a API de arquivos nao apaga)
r = run({"op": "anexar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "alvo": pa, "nome": "Laudo técnico.pdf", "base64": pdf})
ok("mesmo nome de arquivo pode ser anexado de novo (id unico)", r["ok"] == "S" and len(r["_d"]["anexos"]) == 3 and len(set(a["id"] for a in r["_d"]["anexos"])) == 3, r["_d"].get("anexos"))
errado = [a for a in r["_d"]["anexos"] if a["alvo"] == pa][-1]
r = run({"op": "remover_anexo", "chaveRFQ": "RFQ-T-01", "ctx": OUT, "id": errado["id"]})
ok("outro usuario NAO remove anexo", r["ok"] == "N" and "acesso" in r["erro"])
r = run({"op": "remover_anexo", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "id": "PT-nao-existe.pdf"})
ok("remover id inexistente recusado", r["ok"] == "N", r["erro"])
r = run({"op": "remover_anexo", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "id": errado["id"]})
ok("dono remove o anexo escolhido errado", r["ok"] == "S" and len(r["_d"]["anexos"]) == 2 and errado["id"] not in [a["id"] for a in r["_d"]["anexos"]], r)
r = run({"op": "remover_anexo", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "id": errado["id"]})
ok("remover de novo recusado", r["ok"] == "N")
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("removido some ao reabrir e o rascunho continua", len(r["_d"]["anexos"]) == 2 and r["_d"]["parecer"]["geral"] == "Ok no geral v2")
r = run({"op": "salvar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "geral": "Ok no geral v2", "forn": {pa: {"comentario": "Atende"}, pb: {"comentario": "Prazo longo"}}})
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("salvar rascunho depois nao ressuscita o removido", len(r["_d"]["anexos"]) == 2)
r = run({"op": "devolver", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "resultado": "talvez"})
ok("resultado invalido recusado", r["ok"] == "N")
for res in ("aprovado_ressalvas", "reprovado"):
    r = run({"op": "devolver", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "resultado": res, "geral": "  "})
    ok("'%s' sem comentario geral recusado" % res, r["ok"] == "N" and "comentario" in r["erro"], r["erro"])
put("x/TablesMaestro4", json={"TTableMaestro": {"Campo27": "smtp.x", "Campo28": "587", "Campo29": "u@x.com", "Campo30": "p"}})
r = run({"op": "devolver", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "resultado": "reprovado", "geral": "Forn B nao atende a norma", "forn": {pb: {"comentario": "Fora da norma"}}})
ok("devolver reprovado (com SMTP = email para quem solicitou)", r["ok"] == "S" and r["_d"]["notificacao"] == "email" and MAILS[-1][1] == ["comp@x.com"], r)
r = run({"op": "devolver", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "resultado": "aprovado"})
ok("segundo envio recusado", r["ok"] == "N" and "devolvido" in r["erro"], r["erro"])
r = run({"op": "salvar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "geral": "x"})
ok("nao edita apos devolver", r["ok"] == "N")
r = run({"op": "anexar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "alvo": "GERAL", "nome": "a.pdf", "base64": pdf})
ok("nao anexa apos devolver", r["ok"] == "N")
r = run({"op": "remover_anexo", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "id": "x"})
ok("nao remove anexo apos devolver", r["ok"] == "N")
r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
d = r["_d"]
ok("Compras ve o parecer devolvido (resultado, geral, por fornecedor, anexos)", d.get("status") == "devolvido" and d.get("resultado") == "reprovado" and d.get("forn", {}).get(pb, {}).get("comentario") == "Fora da norma" and len(d.get("anexos", [])) == 2, d)
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("requisitante ve o proprio parecer devolvido (so leitura)", r["_d"]["parecer"]["status"] == "devolvido" and r["_d"]["parecer"]["resultado"] == "reprovado")
r = run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
ok("novo pedido abre o ciclo 2 e e-mail ao requisitante", r["ok"] == "S" and r["_d"]["ciclo"] == 2 and MAILS[-1][1] == ["req@x.com"], r)
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("ciclo 2 comeca vazio, com historico do ciclo 1", r["_d"]["parecer"]["status"] == "pendente" and r["_d"]["parecer"]["geral"] == "" and len(r["_d"]["anexos"]) == 0 and len(r["_d"]["historico"]) == 1)
r = run({"op": "devolver", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "resultado": "aprovado"})
ok("aprovado sem comentario e aceito", r["ok"] == "S")
r = run({"op": "listar", "ctx": REQ})
ok("listar mostra devolvido com resultado", r["_d"]["pendentes"] == 0 and r["_d"]["pareceres"][0]["resultado"] == "aprovado")
r = run({"op": "xyz", "ctx": REQ})
ok("op invalida", r["ok"] == "N")

falhas = [n for n, c in RES if not c]
print("\n%d/%d PASS" % (len(RES) - len(falhas), len(RES)))
sys.exit(1 if falhas else 0)
