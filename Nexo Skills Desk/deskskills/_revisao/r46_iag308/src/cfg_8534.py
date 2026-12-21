# -*- coding: utf-8 -*-
"""IAG-308: Configuracoes RC (8276 / hmg 8534), secao 05 Cotacao (RFQ):
interruptor "Mostrar precos ao requisitante no parecer tecnico" (padrao ligado).
A regra fica na Table 21 (CFG:parecer_mostrar_precos {"ativo":"S"|"N"}), NAO na Table 8: o SalvarConfigRFQ regrava a linha
da Table 8 inteira com os campos conhecidos e uma coluna nova exigiria mudar o schema (risco dos INCIDENTE-000003/4).
- PARSE_Carregar_Config_RFQ: devolve parecer_mostrar_precos ("S"|"N")
- PARSE_Salvar_Config_RFQ: se o campo vier no pedido, grava o evento CFG na T21 (so quando muda)
- PARSE_Page_Html: interruptor no fim da secao 05, lido no load e enviado no salvar"""

MARCA = "parecer_mostrar_precos"

LER = r'''
  # IAG-308: regra "mostrar precos ao requisitante no parecer tecnico" (Table 21, padrao S)
  try:
   import requests as _rq308
   _r308 = _rq308.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "CFG:parecer_mostrar_precos", "Ativo": "1"}, timeout=30)
   _e308 = [x for x in ((_r308.json() or {}).get("root") or []) if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26", "")) == "CFG:parecer_mostrar_precos"]
   _e308.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   _v308 = "S"
   if _e308:
    _v308 = "N" if str(json.loads(_e308[-1].get("Campo31") or "{}").get("ativo", "S")).upper() == "N" else "S"
   out["parecer_mostrar_precos"] = _v308
  except Exception:
   out["parecer_mostrar_precos"] = "S"
'''
LER_ANCORA = '  out["cfg_json"] = json.dumps(cfg, ensure_ascii=False)\n'

SALVAR = r'''
  # IAG-308: regra "mostrar precos ao requisitante" -> evento CFG na Table 21 (so quando o campo vem e o valor muda)
  _mp = b.get("parecer_mostrar_precos")
  if _mp is not None:
   import json as _j308, datetime as _d308, requests as _rq308
   _mp = "N" if str(_mp).strip().upper() in ("N", "0", "FALSE", "OFF", "NAO") else "S"
   _T21 = "https://api.desk.ms/TablesMaestro21"
   _atual = "S"
   try:
    _r308 = _rq308.post(_T21 + "/lista", headers=H, json={"Pesquisa": "CFG:parecer_mostrar_precos", "Ativo": "1"}, timeout=30)
    _e308 = [x for x in ((_r308.json() or {}).get("root") or []) if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26", "")) == "CFG:parecer_mostrar_precos"]
    _e308.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
    if _e308:
     _atual = "N" if str(_j308.loads(_e308[-1].get("Campo31") or "{}").get("ativo", "S")).upper() == "N" else "S"
   except Exception:
    _atual = ""
   if _mp != _atual:
    _w308 = _rq308.put(_T21, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "CFG:parecer_mostrar_precos", "Campo27": "ConfigNexo",
     "Campo28": "Configuracoes (Regras de cotacao)", "Campo29": _d308.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
     "Campo31": _j308.dumps({"ativo": _mp})}}, timeout=30)
    if _w308.status_code != 200 or "erro" in _w308.text[:40]:
     out["ok"] = "N"
     out["erro"] = "Regras salvas, mas falhou ao gravar a regra de precos do parecer."
'''
SALVAR_ANCORA = '  out["chave"] = r.text.strip().strip(\'"\')[:12]\n'

HTML_ANCORA = ('<div style="margin-top:16px;display:flex;align-items:center;gap:12px;flex-wrap:wrap">\n'
               '<button type="button" class="btn-primary" id="btn-save-rfq">')
HTML = ('<div class="sec-head" style="margin-top:20px;padding-top:16px;border-top:1px solid var(--line, rgba(6,14,40,.10))">'
        '<div class="txt"><h3>Mostrar preços ao requisitante no parecer técnico</h3>'
        '<p>Ligado: na revisão técnica, o requisitante vê o preço de cada proposta. Desligado: ele vê fornecedor, prazo, condição e anexos, '
        'mas não o valor. Vale para os próximos pedidos de parecer; pedidos já feitos mantêm a regra de quando foram enviados.</p></div>'
        '<div class="switch-row"><span class="state" id="st_parecer_precos">Sim</span><label class="switch">'
        '<input type="checkbox" id="rfq_parecer_precos" checked aria-label="Mostrar preços ao requisitante no parecer técnico">'
        '<span class="track"></span></label></div></div>\n')
JS_LOAD_A = "document.getElementById('rfq_instrucoes_mapa').value=row.Campo29||'';\n"
JS_LOAD_B = (JS_LOAD_A + "var _pp=document.getElementById('rfq_parecer_precos');if(_pp){_pp.checked=String((data&&data.parecer_mostrar_precos)||'S')!=='N';"
             "var _st=document.getElementById('st_parecer_precos');if(_st)_st.textContent=_pp.checked?'Sim':'N\\u00e3o';"
             "_pp.onchange=function(){if(_st)_st.textContent=_pp.checked?'Sim':'N\\u00e3o'}}\n")
JS_SAVE_A = "instrucoes_mapa: document.getElementById('rfq_instrucoes_mapa').value\n};"
JS_SAVE_B = ("instrucoes_mapa: document.getElementById('rfq_instrucoes_mapa').value,\n"
             "parecer_mostrar_precos: (document.getElementById('rfq_parecer_precos')||{checked:true}).checked?'S':'N'\n};")


def _rep(s, a, b):
    assert s.count(a) == 1, "trecho mudou (%d): %r" % (s.count(a), a[:70])
    return s.replace(a, b)


def patch_carregar(src):
    assert MARCA not in src, "IAG-308 ja aplicado no Carregar_Config_RFQ"
    return _rep(src, LER_ANCORA, LER_ANCORA + LER)


def patch_salvar(src):
    assert MARCA not in src, "IAG-308 ja aplicado no Salvar_Config_RFQ"
    return _rep(src, SALVAR_ANCORA, SALVAR_ANCORA + SALVAR)


def patch_html(h):
    assert "rfq_parecer_precos" not in h, "IAG-308 ja aplicado na tela"
    h = _rep(h, HTML_ANCORA, HTML + HTML_ANCORA)
    h = _rep(h, JS_LOAD_A, JS_LOAD_B)
    return _rep(h, JS_SAVE_A, JS_SAVE_B)
