# -*- coding: utf-8 -*-
"""IAG-308 v2 (Configuracoes 8276 / hmg 8534): o interruptor de precos salva sozinho ao ser clicado.
Na v1 ele so era gravado pelo botao "Salvar configuracoes de RFQ" da secao 05; o botao do rodape ("Salvar configuracoes",
SalvarConfigAlcada) nao grava a regra e o gustavo achou que tinha salvo.
- PARSE_Salvar_Config_RFQ: a regra e gravada ANTES da Table 8; com so_regra_parecer=S grava so a regra e NAO toca na Table 8.
- PARSE_Page_Html: onchange do interruptor chama SalvarConfigRFQ {so_regra_parecer:'S', parecer_mostrar_precos}; o evento
  'input' do interruptor nao marca a tela como "alterada" (o rodape nao pede para salvar)."""
import cfg_8534 as V1

MARCA2 = "so_regra_parecer"

SALVAR2 = r'''
  # IAG-308 v2: regra "mostrar precos ao requisitante" -> evento CFG na Table 21 (so quando o campo vem e o valor muda).
  # so_regra_parecer=S: grava so a regra (interruptor salva sozinho) e nao regrava a Table 8.
  _erro308 = ""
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
     _erro308 = "Falhou ao gravar a regra de precos do parecer."
  if str(b.get("so_regra_parecer") or "").strip().upper() == "S":
   out["ok"] = "N" if _erro308 else "S"
   out["erro"] = _erro308
   out["chave"] = ""
   return out
'''
ANCORA_T8 = "  rows8 = _rows(H, 8)\n"
FIM = '\n  if _erro308:\n   out["ok"] = "N"\n   out["erro"] = "Regras salvas, mas " + _erro308[0].lower() + _erro308[1:]\n'

JS_A = ("_pp.onchange=function(){if(_st)_st.textContent=_pp.checked?'Sim':'N\\u00e3o'}}\n")
JS_B = ("_pp.onchange=function(){var on=_pp.checked;if(_st)_st.textContent=on?'Sim':'N\\u00e3o';_pp.disabled=true;"
        "fetch(MAESTRO_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'SalvarConfigRFQ',so_regra_parecer:'S',parecer_mostrar_precos:on?'S':'N'})})"
        ".then(function(r){return r.json()}).then(function(j){_pp.disabled=false;if(!j||j.ok!=='S')throw 0;"
        "showToast(on?'Salvo: o requisitante ver\\u00e1 os pre\\u00e7os nos pr\\u00f3ximos pareceres.':'Salvo: o requisitante n\\u00e3o ver\\u00e1 os pre\\u00e7os nos pr\\u00f3ximos pareceres.')})"
        ".catch(function(){_pp.disabled=false;_pp.checked=!on;if(_st)_st.textContent=_pp.checked?'Sim':'N\\u00e3o';showToast('Erro ao salvar a regra de pre\\u00e7os.',true)})};"
        "_pp.addEventListener('input',function(e){e.stopPropagation()})}\n")
TXT_A = "Vale para os próximos pedidos de parecer; pedidos já feitos mantêm a regra de quando foram enviados."
TXT_B = "Salva na hora, ao clicar. Vale para os próximos pedidos de parecer; pedidos já feitos mantêm a regra de quando foram enviados."


def _rep(s, a, b):
    assert s.count(a) == 1, "trecho mudou (%d): %r" % (s.count(a), a[:70])
    return s.replace(a, b)


def upgrade_salvar(src):
    assert MARCA2 not in src and V1.SALVAR in src, "v1 do Salvar nao encontrada ou v2 ja aplicada"
    src = src.replace(V1.SALVAR, FIM)
    return _rep(src, ANCORA_T8, SALVAR2 + ANCORA_T8)


def upgrade_html(h):
    assert MARCA2 not in h, "v2 da tela ja aplicada"
    h = _rep(h, JS_A, JS_B)
    return _rep(h, TXT_A, TXT_B)
