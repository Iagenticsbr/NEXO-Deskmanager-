# -*- coding: utf-8 -*-
"""R46 / IAG-308 - conferencia ao vivo no hmg.
  python t6_live.py leitura            -> so leitura (telas servidas, status das RFQs com parecer, Regras de cotacao, negativas)
  python t6_live.py pedido <RFQ>       -> desliga a regra de precos (8545 SalvarConfigNexo, master), pede o parecer como gustavo,
                                          confere 'em revisao tecnica' no Listar, preco oculto no abrir e religa a regra (S)."""
import base64, json, os, re, subprocess, sys, time
import requests
from _base import Nexo, OUT

N = Nexo("hmg")
M = N.sign(N.master, "Master")
GE = "gustavo.mattioli@iagenticsbr.com"
G = N.sign(GE, "gustavo mattioli")
OUTRO = N.sign("regressao.iag308.outro@teste.local", "Outro")
RES = []


def ok(nome, cond, det=""):
    RES.append((nome, bool(cond)))
    print(("[PASS] " if cond else "[FAIL] ") + nome + ((" -> " + str(det)[:260]) if det else ""))


def pt(p, ctx):
    r = N.call("minhas", dict(p, acao="ParecerTecnico", ctx=ctx))
    try:
        r["_d"] = json.loads(r.get("dados_json") or "{}")
    except Exception:
        r["_d"] = {}
    return r


def listar():
    d = N.call("rfq", {"acao": "Listar", "ctx": M})
    return d.get("ok"), {q["rfq"]: q for q in json.loads(d.get("dados_json") or "{}").get("rfqs", [])}


def html(url):
    t = requests.get(url + ("&" if "?" in url else "?") + "_v=%d" % time.time(), timeout=120).text.strip()
    if t.startswith("{"):
        j = json.loads(t)
        t = base64.b64decode(j.get("BASE64") or j.get("base64") or "").decode("utf-8", "replace")
    return t


def node(h, tag):
    ruins = []
    for i, js in enumerate(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", h, re.S)):
        fn = os.path.join(OUT, "_srv_%s_%d.js" % (tag, i))
        open(fn, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", fn], capture_output=True, text=True)
        (ruins.append((i, r.stderr[:160])) if r.returncode else os.remove(fn))
    return ruins


modo = sys.argv[1] if len(sys.argv) > 1 else "leitura"
cfg_url = str(N.A.pull("8534")[0]["TMaestro"]["Token"]).replace("&get=true", "")
if modo == "leitura":
    for nome, url, marcas in (("8545", N.frames["minhas"], ("IAG-308 v4", "pt-oc")), ("8531", N.frames["rfq"], ("IAG-308-PARECER-DOSSIE-V3", "'em revisao tecnica'", "revisao:{t:")),
                              ("8534", N.frames["cfg"], ("rfq_parecer_precos",))):
        h = html(url)
        ok("%s servido tem a IAG-308" % nome, all(m in h for m in marcas), len(h))
        ok("%s servido: scripts passam no node --check" % nome, not node(h, nome), node(h, nome))
    r = requests.post(cfg_url, json={"acao": "CarregarConfigRFQ"}, timeout=120).json()
    ok("Regras de cotacao: CarregarConfigRFQ devolve a regra", r.get("ok") == "S" and r.get("parecer_mostrar_precos") in ("S", "N"), {k: r.get(k) for k in ("ok", "parecer_mostrar_precos")})
    s, L = listar()
    ok("Listar ok", s == "S")
    for rfq in ("RFQ-B187FB0D15BA42FC-01", "RFQ-TESTE307EFF8F6BE-01", "RFQ-TESTE3077B64207F-01"):
        c = pt({"op": "consultar", "chaveRFQ": rfq}, M)["_d"]
        q = L.get(rfq, {})
        esp = "em revisao tecnica" if c.get("status") == "pendente" else None
        ok("%s: parecer %s -> status '%s'" % (rfq, c.get("status"), q.get("status_detalhado")),
           (q.get("status_detalhado") == esp) if esp else q.get("status_detalhado") != "em revisao tecnica", {k: q.get(k) for k in ("parecer_pendente", "parecer_vence_em")})
    sem = [q["rfq"] for q in L.values() if q.get("status_detalhado") == "em revisao tecnica" and q.get("parecer_pendente") != "S"]
    ok("nenhuma RFQ em revisao sem parecer pendente", not sem, sem)
    r = N.call("minhas", {"acao": "SalvarConfigNexo", "chave": "parecer_mostrar_precos", "ativo": "N", "ctx": OUTRO})
    ok("sem perfil master NAO muda a regra pela Central", r.get("ok") == "N", r.get("erro"))
    r = pt({"op": "abrir", "chaveRFQ": "RFQ-B187FB0D15BA42FC-01"}, OUTRO)
    ok("outro usuario continua sem acesso ao parecer", r.get("ok") == "N", r.get("erro"))
    for ac in ("ListarMinhasRequisicoes", "HomePerfil", "LerConfigNexo"):
        ok("existente: %s ok" % ac, N.call("minhas", {"acao": ac, "ctx": M}).get("ok") == "S")
    lem = pt({"op": "consultar", "chaveRFQ": "RFQ-TESTE3077B64207F-01"}, M)["_d"]
    print("IAG-309 (lembrete das 08:00) na TESTE3077:", {k: lem.get(k) for k in ("lembretes", "ultimo_lembrete", "atrasado", "dias_atraso")})
else:
    rfq = sys.argv[2]
    r = N.call("minhas", {"acao": "SalvarConfigNexo", "chave": "parecer_mostrar_precos", "ativo": "N", "por": "teste IAG-308", "ctx": M})
    ok("master desliga a regra (N)", r.get("ok") == "S", r.get("erro"))
    time.sleep(2)
    c = pt({"op": "consultar", "chaveRFQ": rfq}, G)["_d"]
    ok("consultar ve a regra N antes do pedido", c.get("regra_mostrar_precos") == "N", c)
    r = pt({"op": "solicitar", "chaveRFQ": rfq, "prazo_dias": "3", "ambiente": "iagenticshmg",
            "mensagem": "[TESTE] IAG-308: revisao tecnica sem precos"}, G)
    ok("pedido de parecer com mostrar_precos N (e-mail: %s)" % r["_d"].get("notificacao"), r.get("ok") == "S" and r["_d"].get("mostrar_precos") == "N", r.get("erro") or r["_d"])
    time.sleep(2)
    s, L = listar()
    ok("Listar: RFQ em 'em revisao tecnica'", L.get(rfq, {}).get("status_detalhado") == "em revisao tecnica", {k: L.get(rfq, {}).get(k) for k in ("status_detalhado", "parecer_pendente", "parecer_vence_em")})
    a = pt({"op": "abrir", "chaveRFQ": rfq}, G)["_d"]
    props = a.get("propostas") or []
    ok("requisitante abre sem preco", props and all(p.get("preco") == "" and p.get("preco_oculto") for p in props), [(p.get("fornecedor"), p.get("preco"), p.get("preco_oculto")) for p in props])
    d = json.loads(N.call("rfq", {"acao": "Dossie", "chaveRFQ": rfq, "ctx": M}).get("dossie_json") or "{}")
    ok("Compras continua vendo o preco no dossie", all(float(p.get("preco") or 0) > 0 for p in d.get("propostas", [])), [p.get("preco") for p in d.get("propostas", [])])
    r = N.call("minhas", {"acao": "SalvarConfigNexo", "chave": "parecer_mostrar_precos", "ativo": "S", "por": "teste IAG-308", "ctx": M})
    ok("regra religada (S)", r.get("ok") == "S", r.get("erro"))
    time.sleep(2)
    a = pt({"op": "abrir", "chaveRFQ": rfq}, G)["_d"]
    ok("pedido ja feito continua sem preco", all(p.get("preco_oculto") for p in a.get("propostas") or []))
    r = requests.post(cfg_url, json={"acao": "CarregarConfigRFQ"}, timeout=120).json()
    ok("tela de Regras le a regra religada (S)", r.get("parecer_mostrar_precos") == "S", r.get("parecer_mostrar_precos"))
falhas = [n for n, c in RES if not c]
print("\n%d/%d PASS" % (len(RES) - len(falhas), len(RES)))
sys.exit(1 if falhas else 0)
