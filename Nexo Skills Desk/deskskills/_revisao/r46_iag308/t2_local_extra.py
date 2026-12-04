# -*- coding: utf-8 -*-
# Casos da IAG-308 (regra de precos no parecer), anexados depois dos da IAG-307 e IAG-309.
print("\n--- IAG-308 ---")
seed()


def _cfg_precos(ativo, quando):
    put("x/TablesMaestro21", json={"TTableMaestro": {"Campo26": "CFG:parecer_mostrar_precos", "Campo27": "ConfigNexo", "Campo29": quando,
                                                     "Campo31": json.dumps({"ativo": ativo})}})


r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
ok("sem configuracao a regra e mostrar precos (S)", r["_d"].get("regra_mostrar_precos") == "S", r["_d"])
_cfg_precos("N", "2026-12-01 10:00:00")
r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
ok("regra desligada aparece no consultar", r["_d"].get("regra_mostrar_precos") == "N", r["_d"])
r = run({"op": "solicitar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
ok("pedido grava mostrar_precos N", r["ok"] == "S" and r["_d"].get("mostrar_precos") == "N", r["_d"])
ev = [x for x in DB[21].values() if x["Campo27"] == "ParecerSolicitado" and x["Campo26"] == "PARECER:RFQ-T-01"][-1]
ok("evento ParecerSolicitado tem mostrar_precos N", json.loads(ev["Campo31"]).get("mostrar_precos") == "N")
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
props = r["_d"].get("propostas", [])
ok("requisitante abre sem preco (valor vazio e preco_oculto)", r["ok"] == "S" and props and all(p.get("preco") == "" and p.get("preco_oculto") is True for p in props), props)
ok("abrir informa mostrar_precos N no parecer", r["_d"]["parecer"].get("mostrar_precos") == "N")
ok("sem preco o restante da proposta continua (fornecedor/prazo)", all(p.get("fornecedor") for p in props))
_cfg_precos("S", "2099-01-01 10:00:00")
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": REQ})
ok("religar a regra NAO muda pedido ja feito (continua oculto)", all(p.get("preco_oculto") for p in r["_d"].get("propostas", [])))
r = run({"op": "consultar", "chaveRFQ": "RFQ-T-01", "ctx": COMP})
ok("consultar: pedido N e regra atual S", r["_d"].get("mostrar_precos") == "N" and r["_d"].get("regra_mostrar_precos") == "S", {k: r["_d"].get(k) for k in ("mostrar_precos", "regra_mostrar_precos")})
r = run({"op": "salvar", "chaveRFQ": "RFQ-T-01", "ctx": REQ, "geral": "ok", "forn": {props[0]["chave"]: {"comentario": "Atende"}}})
ok("comentar por fornecedor funciona sem preco", r["ok"] == "S" and r["_d"].get("fornecedores_comentados") == 1, r)
r = run({"op": "solicitar", "chaveRFQ": "RFQ-S-01", "ctx": COMP})
put("x/TablesMaestro7", json={"TTableMaestro": {"Campo26": "RFQ-S-01", "Campo28": "Forn S", "Campo34": "77.70", "Campo33": "Enviada"}})
r = run({"op": "solicitar", "chaveRFQ": "RFQ-S-01", "ctx": COMP})
ok("regra religada: novo pedido com mostrar_precos S", r["ok"] == "S" and r["_d"].get("mostrar_precos") == "S", r["_d"])
r = run({"op": "abrir", "chaveRFQ": "RFQ-S-01", "ctx": REQ})
ok("pedido S mostra o preco", any(p.get("preco") == "77.70" and not p.get("preco_oculto") for p in r["_d"].get("propostas", [])), r["_d"].get("propostas"))
ev = [x for x in DB[21].values() if x["Campo27"] == "ParecerSolicitado" and x["Campo26"] == "PARECER:RFQ-S-01"][-1]
dd = json.loads(ev["Campo31"]); dd.pop("mostrar_precos", None); ev["Campo31"] = json.dumps(dd)
_cfg_precos("N", "2099-02-01 10:00:00")
r = run({"op": "abrir", "chaveRFQ": "RFQ-S-01", "ctx": REQ})
ok("pedido antigo (sem o campo) continua mostrando preco", any(p.get("preco") == "77.70" for p in r["_d"].get("propostas", [])), r["_d"].get("propostas"))
r = run({"op": "abrir", "chaveRFQ": "RFQ-T-01", "ctx": OUT})
ok("outro usuario continua sem acesso", r["ok"] == "N")
