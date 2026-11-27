# -*- coding: utf-8 -*-
"""S2: Agente de Gestao v1.3 rodando LOCALMENTE (API real, SO LEITURA): diagnostico e codigo_bloco mascarado.
Uso: python s2_teste_agente_local.py iagentics|hmg"""
import os, sys, json, time, hmac, hashlib, re
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import s2_build as sb
from r28_env import amb
A = amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics")
ag = json.load(open(os.path.join(AQUI, "r20_inv", "agentes.json"), encoding="utf-8"))[A.prefixo]
nexo = [str(m["Chave"]) for m in A.lista("/Maestro") if m.get("Nome") == "NEXO"][0]
mapa = dict((str(m["Chave"]), m["Nome"]) for m in A.lista("/Maestro"))
code = sb.agente(A.prefixo, ag["segredo"], "https://exemplo", nexo)
F = []
def ok(c, t, extra=""):
    print(("OK   " if c else "FALHA ") + t + (("  " + str(extra)[:400]) if extra and not c else "")); F.append(t) if not c else None
def chamar(acao, params):
    ts = str(int(time.time())); base = "%s|%s|%s" % (acao, ts, json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    g = {"memoria": {"BEGIN_init": {"acao": acao, "ts": ts, "params": params, "sig": hmac.new(ag["segredo"].encode(), base.encode(), hashlib.sha256).hexdigest()},
                     "PARSE_Authorization": {"Authorization": A.tok}}}
    exec(code.split("\n", 1)[1], g); return g["resultado"]
segs = [ag["segredo"]]
d, f = A.pull(nexo); segs += [c["value"] for c in f["constants"] if "SECRET" in c["key"]]
cb = chamar("codigo_bloco", {"chave": nexo, "bloco": "PARSE_App"})
ok(cb.get("ok") == "S" and cb.get("tipo") == "python" and "{{" in __import__("base64").b64decode(cb["codigo_b64"]).decode(), "codigo_bloco NEXO/PARSE_App (%s bytes, %s segredos ocultos)" % (cb.get("tamanho"), cb.get("segredos_ocultos")), cb)
ok(not any(s and s in json.dumps(cb) for s in segs), "nenhum segredo do ambiente no codigo devolvido")
cb2 = chamar("codigo_bloco", {"nome": "NEXO", "bloco": "PARSE_External_MiniApp"})
ok(cb2.get("ok") == "S" and cb2.get("tipo") == "html", "codigo_bloco por NOME (casca html)", cb2)
ok(chamar("codigo_bloco", {"chave": nexo, "bloco": "NAO_EXISTE"}).get("ok") == "N", "bloco inexistente = erro")
mgrs = [k for k, v in mapa.items() if v in ("Nexo - Agente de Gestao", "Nexo Manager")]
ok(all(chamar("codigo_bloco", {"chave": k, "bloco": "PARSE_Router"}).get("ok") == "N" for k in mgrs), "Maestros do Manager/agente protegidos")
cc = [k for k, v in mapa.items() if v == "Nexo - Central de Compradores"][0]
t0 = time.time()
dg = chamar("diagnostico", {"maestro": cc, "tela": "apr", "quando": time.strftime("%Y-%m-%d %H:%M:%S"), "descricao": "teste"})
ok(dg.get("ok") == "S" and dg.get("causa_provavel") and dg.get("resumo_cliente") and dg.get("confianca") in ("alta", "media", "baixa"), "diagnostico (tela apr, CC %s) em %ds" % (cc, time.time() - t0), dg)
print("   confianca:", dg.get("confianca"), "| causa:", dg.get("causa_provavel"))
print("   analisados:", [(x["nome"], x["falhas"], x["amostra"]) for x in dg.get("analisados") or []])
print("   teste_tela:", dg.get("teste_tela"), "| tables bloqueadas:", dg.get("tabelas_bloqueadas"), "| riscos:", [r.get("titulo") for r in dg.get("riscos") or []])
print("   achados:", [(a["nome"], a["bloco"], a["quando"], a["minutos_antes"]) for a in dg.get("achados") or []][:5])
ok((dg.get("teste_tela") or {}).get("ok") == "S", "agente abriu a tela 'apr' do ambiente (teste real)", dg.get("teste_tela"))
print("\n%d falha(s)" % len(F)); sys.exit(1 if F else 0)
