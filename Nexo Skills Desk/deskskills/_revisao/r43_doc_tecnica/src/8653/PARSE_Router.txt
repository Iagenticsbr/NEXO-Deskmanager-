#python,response!
def nexo_catalogo(memoria):
    import requests
    import json
    import re
    import hmac
    import hashlib
    import base64
    from datetime import datetime

    begin = memoria.get("BEGIN_init", {}) or {}
    cron = memoria.get("CRON_comprai_auth", {}) or {}
    if isinstance(cron, str):
        try: cron = json.loads(cron)
        except Exception: cron = {}
    token = cron.get("access_token", "") if isinstance(cron, dict) else ""
    API = "https://api.desk.ms"
    TID = 17  # TablesMaestro17 = Nexo_Catalogo
    SECRET = str(begin.get("_secret") or "")  # reservado; nao usado hoje

    CATS = ["TI e Tecnologia", "Facilities e Infraestrutura", "Administrativo e Escritorio", "Marketing e Eventos", "RH e Treinamento", "Operacoes e Logistica"]
    UNIDS = ["UN", "Servico", "Licenca", "Mensalidade", "Diaria", "Hora", "Kg", "Caixa", "Outro"]
    _UN = {"un": "UN", "und": "UN", "unid": "UN", "unidade": "UN", "pc": "UN", "peca": "UN", "servico": "Servico", "servico": "Servico", "servico ": "Servico", "licenca": "Licenca", "licenca ": "Licenca", "mensalidade": "Mensalidade", "mensal": "Mensalidade", "mes": "Mensalidade", "diaria": "Diaria", "dia": "Diaria", "hora": "Hora", "hr": "Hora", "kg": "Kg", "quilo": "Kg", "caixa": "Caixa", "cx": "Caixa"}

    def clean(v, n=250):
        return str(v if v is not None else "").replace("\x00", "").strip()[:n]

    def norm_un(v):
        raw = clean(v, 40).lower()
        if not raw: return "UN"
        raw2 = raw.replace("\u00e7", "c").replace("\u00e1", "a").replace("\u00e9", "e").replace("\u00ed", "i").replace("\u00f3", "o").replace("\u00fa", "u")
        for u in UNIDS:
            if raw2 == u.lower(): return u
        return _UN.get(raw2, "Outro")

    def norm_cat(v):
        raw = clean(v, 80)
        low = raw.lower()
        for c in CATS:
            if low == c.lower(): return c
        return raw  # deixa passar; a UI valida

    def api(method, path, body=None, timeout=45):
        if not token: raise RuntimeError("Token de integracao indisponivel")
        r = requests.request(method, API + path, headers={"Authorization": token, "Content-Type": "application/json"}, json=body, timeout=timeout)
        try: d = r.json()
        except Exception: d = r.text
        if r.status_code < 200 or r.status_code >= 300:
            raise RuntimeError("API HTTP %d: %s" % (r.status_code, str(d)[:300]))
        if isinstance(d, dict) and d.get("erro"): raise RuntimeError(str(d.get("erro")))
        return d

    def row_out(x):
        return {
            "codigo": x.get("Campo26", ""), "descricao": x.get("Campo27", ""),
            "categoria": x.get("Campo28", ""), "subcategoria": x.get("Campo29", ""),
            "unidade": x.get("Campo30", ""), "preco_referencia": x.get("Campo31", ""),
            "moeda": x.get("Campo32", "") or "BRL", "fornecedor_padrao": x.get("Campo33", ""),
            "conta_contabil": x.get("Campo35", ""), "chave": str(x.get("Chave", "")),
        }

    def montar_busca(r):
        return " ".join([clean(r.get("codigo"), 80), clean(r.get("descricao"), 250), clean(r.get("categoria"), 80), clean(r.get("subcategoria"), 80), clean(r.get("palavras_chave"), 300)]).strip()

    # -------- acoes --------
    def a_buscar():
        termo = clean(begin.get("termo"), 120)
        categoria = clean(begin.get("categoria"), 80)
        try: limite = int(begin.get("limite") or 15)
        except Exception: limite = 15
        limite = max(1, min(limite, 50))
        if not termo and not categoria:
            return {"ok": True, "resultados": [], "total": 0}
        body = {"Pesquisa": termo, "Ativo": "1", "Ordem": []}
        if categoria:
            body["Filtro"] = {"Campo28": [categoria]}
        data = api("POST", "/TablesMaestro%d/lista" % TID, body)
        rows = data.get("root", []) if isinstance(data, dict) else []
        out = []
        for x in rows:
            if str(x.get("Campo36", "S")).strip().upper() == "N":
                continue
            out.append(row_out(x))
            if len(out) >= limite:
                break
        return {"ok": True, "resultados": out, "total": len(out)}

    def a_listar_categorias():
        return {"ok": True, "categorias": CATS, "unidades": UNIDS}

    def a_contar():
        data = api("POST", "/TablesMaestro%d/lista" % TID, {"Pesquisa": "", "Ativo": "1", "Ordem": []})
        return {"ok": True, "total": (data.get("total") if isinstance(data, dict) else None)}

    def a_importar_lote():
        if not begin.get("operador_cod"):
            return {"ok": False, "erro": "Importacao permitida apenas pelo Portal do Operador."}
        linhas = begin.get("linhas")
        if not isinstance(linhas, list) or not linhas:
            return {"ok": False, "erro": "Envie ao menos uma linha em 'linhas'."}
        if len(linhas) > 400:
            return {"ok": False, "erro": "No maximo 400 linhas por lote."}
        modo = clean(begin.get("modo"), 20) or "upsert"
        inser = 0; atual = 0; ignor = 0; erros = []
        for i, ln in enumerate(linhas):
            if not isinstance(ln, dict):
                erros.append("linha %d: formato invalido" % (i + 1)); continue
            cod = clean(ln.get("codigo"), 80)
            desc = clean(ln.get("descricao"), 250)
            if not cod or not desc:
                erros.append("linha %d: codigo e descricao sao obrigatorios" % (i + 1)); ignor += 1; continue
            reg = {
                "Campo26": cod, "Campo27": desc,
                "Campo28": norm_cat(ln.get("categoria")), "Campo29": clean(ln.get("subcategoria"), 120),
                "Campo30": norm_un(ln.get("unidade")), "Campo31": clean(ln.get("preco_referencia"), 40),
                "Campo32": clean(ln.get("moeda"), 10) or "BRL", "Campo33": clean(ln.get("fornecedor_padrao"), 200),
                "Campo34": clean(ln.get("ncm"), 40), "Campo35": clean(ln.get("conta_contabil"), 80),
                "Campo36": (clean(ln.get("ativo"), 4) or "S").upper()[:1],
                "Campo37": clean(ln.get("palavras_chave"), 300),
            }
            reg["Campo38"] = montar_busca({"codigo": cod, "descricao": desc, "categoria": reg["Campo28"], "subcategoria": reg["Campo29"], "palavras_chave": reg["Campo37"]})
            existente = None
            if modo == "upsert":
                try:
                    f = api("POST", "/TablesMaestro%d/lista" % TID, {"Pesquisa": cod, "Ativo": "1", "Ordem": []})
                    for x in (f.get("root", []) if isinstance(f, dict) else []):
                        if str(x.get("Campo26", "")).strip() == cod:
                            existente = x; break
                except Exception as e:
                    erros.append("linha %d (%s): busca falhou: %s" % (i + 1, cod, str(e)[:120])); continue
            try:
                if existente:
                    reg["Chave"] = str(existente.get("Chave", ""))
                    api("PUT", "/TablesMaestro%d" % TID, {"TTableMaestro": reg})
                    atual += 1
                else:
                    reg["Chave"] = ""
                    api("PUT", "/TablesMaestro%d" % TID, {"TTableMaestro": reg})
                    inser += 1
            except Exception as e:
                erros.append("linha %d (%s): %s" % (i + 1, cod, str(e)[:120]))
        return {"ok": True, "inseridos": inser, "atualizados": atual, "ignorados": ignor, "erros": erros[:50], "processadas": len(linhas)}

    def pagina_import():
        html = "<!DOCTYPE html><html lang='pt-BR'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Nexo - Catalogo de Materiais</title><body style=\"margin:0;font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#eef2fb;color:#0e1b3d\"><div style=\"max-width:820px;margin:0 auto;padding:28px 20px 60px\"><h1 style=\"font-size:1.5rem;margin:0 0 4px\">Catalogo de Materiais &mdash; Nexo</h1><p style=\"color:#5b6b8c;margin:0 0 22px\">Importe a base de materiais/produtos ja categorizados. Aceita CSV (UTF-8, separador virgula ou ponto-e-virgula). Colunas: <code>codigo,descricao,categoria,subcategoria,unidade,preco_referencia,moeda,fornecedor_padrao,ncm,conta_contabil,ativo,palavras_chave</code>. <code>codigo</code> e <code>descricao</code> sao obrigatorios; a importacao atualiza pelo <code>codigo</code> (upsert).</p><div id='status' style=\"padding:12px 14px;border-radius:10px;background:#fff;border:1px solid #dce3f4;margin-bottom:16px\">Carregando total do catalogo&hellip;</div><input type='file' id='arq' accept='.csv,text/csv' style=\"margin-bottom:14px\"><br><button id='btn' disabled style=\"padding:10px 18px;border:0;border-radius:9px;background:#2f6bff;color:#fff;font-size:15px;cursor:pointer\">Importar</button><pre id='log' style=\"margin-top:18px;background:#0e1b3d;color:#cdd8f5;padding:14px;border-radius:10px;max-height:340px;overflow:auto;font-size:12.5px;white-space:pre-wrap\"></pre></div><script>\nvar URL=location.origin+location.pathname+location.search;\nvar OPCOD=__OPCOD__;\nvar $=function(s){return document.querySelector(s)};\nfunction log(m){$('#log').textContent+=m+'\\n';$('#log').scrollTop=$('#log').scrollHeight}\nfunction api(payload){return fetch(URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}).then(function(r){return r.json()})}\napi({acao:'contar'}).then(function(d){$('#status').textContent='Catalogo atual: '+((d&&d.total)||0)+' itens.'}).catch(function(){$('#status').textContent='Nao foi possivel ler o total agora.'});\nfunction parseCSV(txt){var sep=(txt.split('\\n')[0].indexOf(';')>-1&&txt.split('\\n')[0].indexOf(',')===-1)?';':',';var lines=txt.replace(/\\r/g,'').split('\\n').filter(function(l){return l.trim().length});var head=lines.shift().split(sep).map(function(h){return h.trim().toLowerCase()});return lines.map(function(l){var cells=[];var cur='';var q=false;for(var i=0;i<l.length;i++){var c=l[i];if(c=='\"'){q=!q}else if(c==sep&&!q){cells.push(cur);cur=''}else{cur+=c}}cells.push(cur);var o={};head.forEach(function(h,i){o[h]=(cells[i]||'').trim().replace(/^\"|\"$/g,'')});return o})}\nvar ROWS=[];\n$('#arq').addEventListener('change',function(e){var f=e.target.files[0];if(!f)return;var rd=new FileReader();rd.onload=function(){try{ROWS=parseCSV(String(rd.result));log('Arquivo lido: '+ROWS.length+' linhas.');$('#btn').disabled=ROWS.length===0}catch(err){log('Erro ao ler CSV: '+err.message)}};rd.readAsText(f,'utf-8')});\n$('#btn').addEventListener('click',function(){if(!ROWS.length)return;$('#btn').disabled=true;var i=0,B=150,tot={inseridos:0,atualizados:0,ignorados:0,erros:[]};function next(){if(i>=ROWS.length){log('\\nCONCLUIDO. Inseridos: '+tot.inseridos+' | Atualizados: '+tot.atualizados+' | Ignorados: '+tot.ignorados+' | Erros: '+tot.erros.length);tot.erros.slice(0,20).forEach(function(e){log('  - '+e)});$('#btn').disabled=false;api({acao:'contar'}).then(function(d){$('#status').textContent='Catalogo atual: '+((d&&d.total)||0)+' itens.'});return}var lote=ROWS.slice(i,i+B);log('Enviando linhas '+(i+1)+'..'+(i+lote.length)+' de '+ROWS.length+'\\u2026');api({acao:'importar_lote',operador_cod:OPCOD,modo:'upsert',linhas:lote}).then(function(d){if(!d||!d.ok){log('  FALHA no lote: '+((d&&d.erro)||'erro'));$('#btn').disabled=false;return}tot.inseridos+=d.inseridos||0;tot.atualizados+=d.atualizados||0;tot.ignorados+=d.ignorados||0;(d.erros||[]).forEach(function(e){tot.erros.push(e)});i+=B;setTimeout(next,120)}).catch(function(err){log('  ERRO de rede: '+err.message);$('#btn').disabled=false})}next()});\n</script></body></html>"
        html = html.replace("__OPCOD__", json.dumps(str(begin.get("operador_cod") or "")))
        return {"type": "text/html", "base64": base64.b64encode(html.encode("utf-8")).decode("ascii")}

    acao = clean(begin.get("acao"), 40)
    try:
        if acao == "buscar": return a_buscar()
        if acao == "listar_categorias": return a_listar_categorias()
        if acao == "contar": return a_contar()
        if acao == "importar_lote": return a_importar_lote()
        if begin.get("operador_cod"): return pagina_import()
        return {"ok": False, "erro": "Acao nao reconhecida. Use acao=buscar|listar_categorias|contar|importar_lote."}
    except Exception as e:
        return {"ok": False, "erro": str(e)[:300]}

response = nexo_catalogo(memoria)
