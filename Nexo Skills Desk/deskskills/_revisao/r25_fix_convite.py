# -*- coding: utf-8 -*-
"""R25: corrige o "HTTP_Enviar_Convite_RFQ 500 - SMTP 553 recipient address <>" do Sourcing (8451 iagentics / 8536 hmg).

Causa: quando o PARSE_Provisionar_Fornecedor RECUSA o convite (e-mail invalido, convite duplicado, fornecedor novo sem
descricao, convite nao registrado) ele devolve ok="N" e email="" para "suprimir" o envio - mas o fluxo chamava o SMTP
SEMPRE. Resultado: (1) SMTP com destinatario vazio -> 553 (falha no log / Nexo Manager); (2) a copia de rastreio era
enviada mesmo sem convite; (3) o webhook devolvia a resposta do ultimo SMTP (sucesso) e a tela do comprador mostrava
"Convite enviado" para um convite recusado.

Correcao (mesmo padrao do 8162 IF_Aprovar_OK):
  PARSE_Provisionar_Fornecedor -> IF_Convite_OK (ok="S" e email!="")
      TRUE_Convite_OK  -> HTTP_Enviar_Convite_RFQ -> HTTP_Enviar_Copia_Rastreio   (inalterados)
      FALSE_Convite_OK -> devolve {ok:"N", erro:<motivo>}  (sem SMTP)
  + PARSE_Provisionar_Fornecedor ganha o campo "erroMsg" (motivo sem aspas/quebras, seguro para o template do FALSE).
Uso: python r25_fix_convite.py iagentics|hmg [--apply]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb

AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
P = "PARSE_Provisionar_Fornecedor"
ANC_RESP = "\nresponse = {\n"
ANC_ERRO = '    "erro": erro\n}'
NOVO_ERRO_MSG = '''
# R25: motivo da recusa sem aspas/quebras (vai para o template do FALSE_Convite_OK)
import re as _re25
_erro_msg = _re25.sub(r"[^0-9A-Za-z .,:;()/_|@-]", " ", str(erro or "")).strip(" |")
_erro_msg = _re25.sub(r"\\s+", " ", _erro_msg)
_erro_partes = [s.strip() for s in _erro_msg.split("|") if s.strip()]
_erro_msg = (next((s for s in _erro_partes if s.split(":")[0] in ("email_invalido", "convite_duplicado", "descricao_obrigatoria", "erro_criar_cliente", "convite_nao_registrado")), "") or (_erro_partes[0] if _erro_partes else ""))[:300]
if hard_fail and not _erro_msg:
    _erro_msg = "convite_recusado"
'''
BLOCOS = [
    {"name": "IF_Convite_OK", "statement": "{{PARSE_Provisionar_Fornecedor.ok}}=\"S\" and {{PARSE_Provisionar_Fornecedor.email}}!=\"\""},
    {"name": "TRUE_Convite_OK", "return": {"msg": "", "pass": True}},
    {"name": "FALSE_Convite_OK", "return": {"ok": "N", "erro": "{{PARSE_Provisionar_Fornecedor.erroMsg}}", "pass": True}},
]


V1_ERRO_MSG = '''
# R25: motivo da recusa sem aspas/quebras (vai para o template do FALSE_Convite_OK)
import re as _re25
_erro_msg = _re25.sub(r"[^0-9A-Za-z .,:;()/_|@-]", " ", str(erro or "")).strip(" |")
_erro_msg = _re25.sub(r"\\s+", " ", _erro_msg)[:300]
if hard_fail and not _erro_msg:
    _erro_msg = "convite_recusado"
'''


def patch_parse(src):
    if V1_ERRO_MSG in src:  # 1a versao (publicada no hmg) -> volta ao original antes de aplicar a atual
        src = src.replace(V1_ERRO_MSG, "").replace('    "erro": erro,\n    "erroMsg": _erro_msg\n}', ANC_ERRO)
    assert src.count(ANC_RESP) == 1 and src.count(ANC_ERRO) == 1, "ancoras do PARSE nao encontradas"
    assert "_erro_msg" not in src, "ja aplicado"
    out = src.replace(ANC_RESP, NOVO_ERRO_MSG + ANC_RESP).replace(ANC_ERRO, '    "erro": erro,\n    "erroMsg": _erro_msg\n}')
    compile(out.split("\n", 1)[1], P, "exec")
    return out


def patch_tree(tree):
    paths = tree.split(";")
    base = [p for p in paths if p.endswith("." + P)]
    assert len(base) == 1, base
    b = base[0]
    if "IF_Convite_OK" in tree:  # ja aplicado (upgrade so do PARSE)
        return tree
    velho = b + ".HTTP_Enviar_Convite_RFQ"
    assert velho in paths and velho + ".HTTP_Enviar_Copia_Rastreio" in paths, "arvore inesperada"
    novo = []
    for p in paths:
        if p == velho or p.startswith(velho + "."):
            p = p.replace(velho, b + ".IF_Convite_OK.TRUE_Convite_OK.HTTP_Enviar_Convite_RFQ", 1)
        novo.append(p)
        if p == b:
            novo += [b + ".IF_Convite_OK", b + ".IF_Convite_OK.TRUE_Convite_OK", b + ".IF_Convite_OK.FALSE_Convite_OK"]
    return ";".join(novo)


def validar(f):
    nomes = [x["name"] for x in f["config"]]
    assert len(nomes) == len(set(nomes)), "nomes duplicados"
    paths = [p for p in f["tree"].split(";") if p]
    for p in paths:
        assert p.split(".")[-1] in nomes, "no sem bloco: " + p
        if "." in p:
            assert p.rsplit(".", 1)[0] in paths, "pai ausente: " + p
    usados = set(p.split(".")[-1] for p in paths)
    assert set(nomes) <= usados, "bloco fora da arvore: %s" % (set(nomes) - usados)


A = Amb(AMB); A.login()
chave = [m["Chave"] for m in A.lista("/Maestro") if m.get("Nome") == "RFQ - Sourcing de Fornecedores (IA)"][0]
d, f = A.pull(chave)
orig = json.loads(json.dumps(f))
validar(orig)
blk = next(x for x in f["config"] if x["name"] == P)
antes = blk["jsonata"]
blk["jsonata"] = patch_parse(antes)
if isinstance(blk.get("response_model"), dict):
    blk["response_model"]["erroMsg"] = ""
i = [x["name"] for x in f["config"]].index(P)
if "IF_Convite_OK" not in [x["name"] for x in f["config"]]:
    f["config"][i + 1:i + 1] = json.loads(json.dumps(BLOCOS))
f["tree"] = patch_tree(f["tree"])
validar(f)
mud = [x["name"] for x in f["config"] if x != next((o for o in orig["config"] if o["name"] == x["name"]), None)]
assert mud and set(mud) <= set([P] + [b["name"] for b in BLOCOS]), mud
assert [x for x in f["config"] if x["name"] in [b["name"] for b in BLOCOS]] == BLOCOS, "blocos do IF divergentes"
print("[%s Sourcing %s] %s %d -> %d bytes (compila); +3 blocos; arvore %d -> %d caminhos" % (
    AMB, chave, P, len(antes), len(blk["jsonata"]), len(orig["tree"].split(";")), len(f["tree"].split(";"))))
for p in f["tree"].split(";"):
    if "Convite" in p:
        print("   ", p.split("PARSE_Config_Sourcing.")[-1])
if not APPLY:
    print("dry-run"); sys.exit(0)
print("backup:", A.backup(chave, d, "R25-CONVITE"))
A.put_fluxo(chave, f)
d2, f2 = A.pull(chave)
assert f2["config"] == f["config"] and f2["tree"] == f["tree"], "conferencia pos-PUT falhou"
print("publicado e conferido")
