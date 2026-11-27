# -*- coding: utf-8 -*-
"""
Execução da Migração do Nexo (iagentics -> cvhhmg)
Utiliza as ações da API do Nexo Manager (Maestro 8923):
- inventario
- analisar
- criar_table (28 tabelas com fallback de sem_anexo)
- criar_maestro (15 cascas com registro na pasta 'Nexo Compras')
- criar_cron (3 crons, com chaves do cvhhmg no CRON_comprai_auth)
- publicar (15 fluxos com webhooks, tables e URLs remapeados)
- criar_embed (5 embeds)
- verificacao final
"""
import sys, os, json, time, requests, base64, re

URL = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8923.zS8OLsnUqHXfNDEZHRTI5aNQvsmq1FWIbXPFkt2tA8VCQvy7jkzlyr1xBGlwL3W9"
OP_CVH = "dfe611088af221b3c8c18045407e5f8903ea6367"
AMB_CVH = "06a1a8c69527cdeaf24718722048d0ca1f67d0ee"

LOG_FILE = r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json"

ticket = ""
destino_sessao = {}

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def obter_ticket():
    log("Obtendo ticket assinado do Nexo Manager...")
    p = {
        "prefixo": "iagentics",
        "operador_cod": "4",
        "perfil_cod": "4",
        "grupo_cod": "6",
        "idioma": "pt_br",
        "modo_escuro": "0"
    }
    r = requests.post(URL, json=p, timeout=60).json()
    h = base64.b64decode(r["base64"]).decode("utf-8")
    tk = re.search(r'var TICKET="([^"]*)"', h).group(1)
    return tk

def api(payload, timeout=120):
    global ticket, destino_sessao
    payload["ticket"] = ticket
    payload["origem"] = {"prefixo": "iagentics", "token": "atual"}
    if destino_sessao:
        payload["destino"] = destino_sessao

    for tent in range(3):
        try:
            r = requests.post(URL, json=payload, timeout=timeout)
            j = r.json()
            res = j.get("resultado", j)
            return res
        except Exception as e:
            if tent == 2:
                raise
            time.sleep(2)

def main():
    global ticket, destino_sessao
    ticket = obter_ticket()
    log("Ticket obtido com sucesso.")

    # Conectar destino
    log("Conectando ao ambiente destino cvhhmg...")
    r_conn = api({
        "acao": "conectar",
        "lado": "destino",
        "prefixo": "cvhhmg",
        "chave_operador": OP_CVH,
        "chave_ambiente": AMB_CVH
    })
    assert r_conn.get("ok") == "S", f"Falha na conexão: {r_conn.get('erro')}"
    destino_sessao = {"prefixo": "cvhhmg", "token": r_conn["token"]}
    log(f"Destino conectado: {r_conn.get('prefixo_confirmado')}. Maestros existentes: {r_conn.get('maestros')}, Tables: {r_conn.get('tables')}")

    # Inventário
    log("Lendo inventário da origem...")
    inv = api({"acao": "inventario"})
    assert inv.get("ok") == "S", "Falha ao obter inventario"
    tables = inv.get("tables", [])
    maestros = inv.get("maestros", [])
    crons = inv.get("crons", [])
    embeds = inv.get("embeds", [])
    log(f"Inventário: {len(tables)} Tables, {len(maestros)} Maestros, {len(crons)} Crons, {len(embeds)} Embeds.")

    # Analisar Maestros (obter tokens de origem)
    log("Analisando Maestros da origem para captura de tokens...")
    analises = {}
    for m in maestros:
        an = api({"acao": "analisar", "chave": m["chave"]})
        assert an.get("ok") == "S", f"Falha ao analisar Maestro {m['chave']}"
        analises[m["chave"]] = an
    log("Análise concluída.")

    estado = {
        "tables": {},
        "maestros": {},
        "crons": {},
        "publicados": {},
        "embeds": {}
    }

    # 1. Migrar Tables
    log(f"--- Iniciando migração das {len(tables)} Tables ---")
    for idx, t in enumerate(tables, 1):
        ck = t["chave"]
        log(f"[{idx}/{len(tables)}] Criando Table {t['chave']} ({t['titulo']})...")
        r = api({
            "acao": "criar_table",
            "chave": t["chave"],
            "reservada": "N",
            "chave_destino_existente": "",
            "recuperar": "S",
            "sem_anexo": "S",
            "excluir": []
        })
        assert r.get("ok") == "S", f"Erro na Table {t['chave']}: {r.get('erro')}"
        estado["tables"][ck] = r
        div = f" | DIVERGÊNCIAS: {r.get('divergencias')}" if r.get('divergencias') else ""
        av = f" | AVISOS: {r.get('avisos')}" if r.get('avisos') else ""
        log(f"  -> OK: destino número {r.get('numero_destino')} (chave {r.get('chave_destino')}){div}{av}")
        time.sleep(0.5)

    # 2. Migrar Cascas dos Maestros
    log(f"--- Iniciando criação das cascas dos {len(maestros)} Maestros ---")
    for idx, m in enumerate(maestros, 1):
        log(f"[{idx}/{len(maestros)}] Criando casca Maestro {m['chave']} ({m['nome']})...")
        r = api({
            "acao": "criar_maestro",
            "chave": m["chave"],
            "chave_destino_existente": "",
            "recuperar": "S",
            "excluir": []
        })
        assert r.get("ok") == "S", f"Erro no Maestro {m['chave']}: {r.get('erro')}"
        estado["maestros"][m["chave"]] = {
            "chave_destino": r["chave_destino"],
            "destino": r["destino"],
            "origem": analises[m["chave"]]["tokens"]
        }
        log(f"  -> OK: casca {r.get('chave_destino')} criada na pasta '{r.get('pasta')}'")
        time.sleep(0.5)

    # Montar Mapa
    mapa = {"tables": {}, "maestros": {}}
    for t in tables:
        x = estado["tables"].get(t["chave"])
        if x:
            mapa["tables"][str(t["numero"])] = str(x["numero_destino"])
    for m in maestros:
        x = estado["maestros"].get(m["chave"])
        an = analises.get(m["chave"])
        if x and an:
            mapa["maestros"][m["chave"]] = {
                "chave_destino": x["chave_destino"],
                "origem": an["tokens"],
                "destino": x["destino"]
            }

    # 3. Migrar Crons
    log(f"--- Iniciando criação/atualização dos {len(crons)} Crons ---")
    for idx, c in enumerate(crons, 1):
        log(f"[{idx}/{len(crons)}] Criando Cron {c['chave']} ({c['nome']})...")
        is_auth = (c.get("requisicao") == "autenticacao")
        r = api({
            "acao": "criar_cron",
            "chave": c["chave"],
            "chave_destino_existente": "",
            "recuperar": "S",
            "excluir": [],
            "mapa": mapa,
            "ativar": "S",
            "chave_operador_destino": OP_CVH if is_auth else "",
            "chave_ambiente_destino": AMB_CVH if is_auth else ""
        })
        assert r.get("ok") == "S", f"Erro no Cron {c['chave']}: {r.get('erro')}"
        estado["crons"][c["chave"]] = r
        log(f"  -> OK: Cron criado/configurado (destino {r.get('chave_destino')}, ativo: {r.get('ativo')})")
        time.sleep(0.5)

    # 4. Publicar Fluxos dos Maestros com Referências Remapeadas
    log(f"--- Publicando fluxos transformados dos {len(maestros)} Maestros ---")
    erros_residuos = []
    for idx, m in enumerate(maestros, 1):
        cd = estado["maestros"][m["chave"]]["chave_destino"]
        log(f"[{idx}/{len(maestros)}] Publicando fluxo de {m['nome']} (origem {m['chave']} -> destino {cd})...")
        r = api({
            "acao": "publicar",
            "chave": m["chave"],
            "chave_destino": cd,
            "mapa": mapa,
            "segredos": {},
            "overrides": {}
        })
        assert r.get("ok") == "S", f"Erro ao publicar Maestro {m['chave']}: {r.get('erro')}"
        estado["publicados"][m["chave"]] = r
        residuos = r.get("residuos", [])
        stats = r.get("estatisticas", {})
        log(f"  -> OK: {r.get('bytes')} bytes. Substituições: {stats.get('webhooks')} webhooks, {stats.get('tables')} tables, {stats.get('prefixo')} prefixos.")
        if residuos:
            log(f"  AVISO: Resíduos encontrados: {residuos}")
            erros_residuos.append((m["nome"], residuos))
        time.sleep(0.5)

    # 5. Migrar Embeds
    log(f"--- Criando os {len(embeds)} Embeds ---")
    for idx, e in enumerate(embeds, 1):
        log(f"[{idx}/{len(embeds)}] Criando Embed {e['chave']} ({e['titulo']})...")
        r = api({
            "acao": "criar_embed",
            "chave": e["chave"],
            "chave_destino_existente": "",
            "recuperar": "S",
            "excluir": [],
            "mapa": mapa
        })
        assert r.get("ok") == "S", f"Erro no Embed {e['chave']}: {r.get('erro')}"
        estado["embeds"][e["chave"]] = r
        log(f"  -> OK: Embed criado (destino {r.get('chave_destino')})")
        time.sleep(0.5)

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump({"estado": estado, "mapa": mapa, "erros_residuos": erros_residuos}, f, ensure_ascii=False, indent=2)

    log("=== MIGRAÇÃO CONCLUÍDA COM SUCESSO! ===")
    log(f"Log gravado em: {LOG_FILE}")
    if erros_residuos:
        log(f"Resíduos pendentes: {len(erros_residuos)}")
    else:
        log("Zero resíduos de produção/iagentics detectados.")

if __name__ == "__main__":
    main()
