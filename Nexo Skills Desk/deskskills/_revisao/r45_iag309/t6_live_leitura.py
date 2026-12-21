# -*- coding: utf-8 -*-
"""R45 / IAG-309 - conferencia ao vivo SO LEITURA no hmg:
- telas servidas com a IAG-309 (8545 v3, 8531 v2) e scripts passam no node --check
- consultar/abrir/listar devolvem prazo nas RFQs de teste existentes; pedido antigo ganha vencimento calculado
- LerConfigNexo e negativas (sem perfil nao salva o prazo padrao; outro usuario nao ve o parecer)
- quantos fornecedores 'Convidado' existem (efeito colateral de chamar o FUPAutomatico a mao)"""
import base64, json, os, re, subprocess, sys, time
import requests
from _base import Nexo, OUT

N = Nexo("hmg")
M = N.sign(N.master, "Master")
G = N.sign("gustavo.mattioli@iagenticsbr.com", "gustavo mattioli")
OUTRO = N.sign("regressao.iag309.outro@teste.local", "Outro")
RES = []


def ok(nome, cond, det=""):
    RES.append((nome, bool(cond)))
    print(("[PASS] " if cond else "[FAIL] ") + nome + ((" -> " + str(det)[:240]) if det else ""))


def html(frame):
    t = requests.get(N.frames[frame] + "&_v=%d" % time.time(), timeout=120).text.strip()
    if t.startswith("{"):
        j = json.loads(t)
        t = base64.b64decode(j.get("BASE64") or j.get("base64") or "").decode("utf-8", "replace")
    return t


for frame, marcas, tag in (("minhas", ("/* IAG-309 v3 */", "fx_pt_prazo", "ptPrazoRi"), "8545"), ("rfq", ("IAG-309-PARECER-DOSSIE-V2", "selCard"), "8531")):
    h = html(frame)
    ok("%s servido tem a IAG-309" % tag, all(m in h for m in marcas), len(h))
    ruins = []
    for i, js in enumerate(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", h, re.S)):
        fn = os.path.join(OUT, "_srv_%s_%d.js" % (tag, i))
        open(fn, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", fn], capture_output=True, text=True)
        if r.returncode:
            ruins.append((i, r.stderr[:200]))
        else:
            os.remove(fn)
    ok("%s servido: scripts passam no node --check" % tag, not ruins, ruins)


def pt(payload, ctx, frame="minhas"):
    r = N.call(frame, dict(payload, acao="ParecerTecnico", ctx=ctx))
    try:
        r["_d"] = json.loads(r.get("dados_json") or "{}")
    except Exception:
        r["_d"] = {}
    return r


for rfq in ("RFQ-B187FB0D15BA42FC-01", "RFQ-TESTE307EFF8F6BE-01"):
    r = pt({"op": "consultar", "chaveRFQ": rfq}, M)
    d = r["_d"]
    ok("consultar %s: prazo calculado" % rfq, r.get("ok") == "S" and d.get("prazo_padrao") and (not d.get("existe") or re.match(r"^\d{4}-\d{2}-\d{2}$", str(d.get("vence_em")))),
       {k: d.get(k) for k in ("existe", "status", "prazo_dias", "vence_em", "atrasado", "dias_atraso", "lembretes", "prazo_padrao")})
    ok("consultar %s: linha do tempo" % rfq, isinstance(d.get("linha_do_tempo"), list) and len(d.get("linha_do_tempo")) >= 1, [x.get("tipo") for x in d.get("linha_do_tempo") or []])
r = pt({"op": "listar"}, G)
ok("listar do gustavo traz vence_em", r.get("ok") == "S" and all("vence_em" in x for x in r["_d"].get("pareceres", [])), [(x["rfq"], x["status"], x.get("vence_em"), x.get("atrasado")) for x in r["_d"].get("pareceres", [])])
r = pt({"op": "abrir", "chaveRFQ": "RFQ-B187FB0D15BA42FC-01"}, G)
ok("abrir (dono) traz o prazo no parecer", r.get("ok") == "S" and r["_d"].get("parecer", {}).get("vence_em"), {k: r["_d"].get("parecer", {}).get(k) for k in ("status", "vence_em", "atrasado", "lembretes")})
r = pt({"op": "abrir", "chaveRFQ": "RFQ-B187FB0D15BA42FC-01"}, OUTRO)
ok("outro usuario continua sem acesso", r.get("ok") == "N" and "acesso" in str(r.get("erro")), r.get("erro"))
for c, nome in (("", "sem ctx"), (M + "x", "forjado"), (N.sign(N.master, ttl=-10), "expirado")):
    r = pt({"op": "consultar", "chaveRFQ": "RFQ-B187FB0D15BA42FC-01"}, c)
    ok("guard nega %s" % nome, r.get("ok") == "N" and "Sessao" in str(r.get("erro")), r.get("erro"))
r = N.call("minhas", {"acao": "SalvarConfigNexo", "chave": "parecer_prazo_dias", "valor": 5, "ctx": OUTRO})
ok("sem perfil master NAO salva o prazo padrao", r.get("ok") == "N", r.get("erro"))
r = N.call("minhas", {"acao": "LerConfigNexo", "ctx": M})
cfg = json.loads(r.get("config_json") or "{}")
ok("LerConfigNexo ok (prazo padrao atual: %s)" % ((cfg.get("parecer_prazo_dias") or {}).get("valor", "nao configurado -> 3")), r.get("ok") == "S", sorted(cfg))
for ac in ("ListarMinhasRequisicoes", "HomePerfil", "ListarPerfis"):
    r = N.call("minhas", {"acao": ac, "ctx": M})
    ok("existente: %s ok" % ac, r.get("ok") == "S", r.get("erro"))
d = json.loads(N.call("rfq", {"acao": "Listar", "ctx": M}).get("dados_json") or "{}")
pend = [(q["rfq"], q.get("convidados"), q.get("respondidos")) for q in d.get("rfqs", []) if int(q.get("convidados") or 0) > int(q.get("respondidos") or 0)]
print("RFQs com fornecedor 'Convidado' sem resposta (o FUPAutomatico cobraria):", pend)
falhas = [n for n, c in RES if not c]
print("\n%d/%d PASS" % (len(RES) - len(falhas), len(RES)))
sys.exit(1 if falhas else 0)
