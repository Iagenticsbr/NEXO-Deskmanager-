#python,resultado!
def logica(memoria):
 # =====================================================================
 # Nexo - Agente de Correcao (instalado em CADA ambiente com Nexo)
 # Unico ponto de ESCRITA do suporte: aplica/desfaz edicoes exatas num
 # bloco de codigo de um Maestro, a pedido assinado do Nexo Manager
 # (segredo proprio, diferente do Agente de Gestao; janela de 5 min).
 # Regras: so blocos de codigo; edicoes unicas e reversiveis; confere o
 # hash do codigo antes; Python precisa compilar; nunca mexe em Tables,
 # constantes, crons, embeds, nem nos Maestros do Manager/agentes.
 # Para desligar a escrita: desative este Maestro no Painel.
 # =====================================================================
 import requests, json, re, time, hmac, hashlib, base64, ast, urllib.parse
 b = memoria.get("BEGIN_init", {}) or {}
 SEGREDO = "__FIX_SEGREDO__"
 PREFIXO = "__PREFIXO__"
 HOST = "https://%s.desk.ms" % PREFIXO
 VERSAO = "1.0"

 class Falha(Exception):
  pass

# __COMUM_FIX__

 def autenticar():
  acao = str(b.get("acao") or ""); ts = str(b.get("ts") or ""); sig = str(b.get("sig") or "")
  par = b.get("params") or {}
  if not ts.isdigit() or abs(time.time() - int(ts)) > 300 or not isinstance(par, dict):
   raise Falha("pedido expirado ou sem horario")
  base = "%s|%s|%s" % (acao, ts, json.dumps(par, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
  if SEGREDO.startswith("__") or not hmac.compare_digest(hmac.new(SEGREDO.encode(), base.encode("utf-8"), hashlib.sha256).hexdigest(), sig):
   raise Falha("assinatura invalida")
  return acao, par

 TK = {"t": ""}
 def H():
  return {"Authorization": TK["t"], "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}

 def post(caminho, dados, **extra):
  f = {"Dados": json.dumps(dados, ensure_ascii=False)}; f.update(extra)
  r = requests.post(HOST + caminho, data=f, headers=H(), timeout=90)
  try:
   return r.json()
  except Exception:
   return {"erro": "HTTP %d" % r.status_code}

 def achar_chave(par):
  ch = re.sub(r"\D", "", str(par.get("chave") or ""))
  if ch:
   return ch
  nome = str(par.get("nome") or "").strip()
  if not nome:
   raise Falha("informe o Maestro")
  vistos = {}
  for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}]):
   r = post("/Maestro/lista", {"Pesquisa": nome, "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false")
   for x in r.get("root") or []:
    if str(x.get("Nome")) == nome:
     vistos[str(x.get("Chave"))] = x
  if len(vistos) != 1:
   raise Falha("Maestro '%s' %s neste ambiente" % (nome, "nao existe" if not vistos else "existe mais de uma vez"))
  return list(vistos)[0]

 def pull(ch):
  r = post("/Maestro", {"Chave": str(ch)}, Origem="Construtor", App="Ticket")
  tm = r.get("TMaestro") or {}
  if not tm.get("Nome"):
   raise Falha("Maestro %s nao encontrado" % ch)
  if tm.get("Nome") in PROTEGIDOS:
   raise Falha("o Maestro %s e protegido (Manager/agentes) e nao pode ser alterado pelo Auto Fix" % tm.get("Nome"))
  return tm, json.loads(tm.get("Fluxo") or "{}")

 def put(ch, fluxo):
  fb64 = base64.b64encode(urllib.parse.quote(json.dumps(fluxo, ensure_ascii=False), safe="").encode()).decode()
  dados = json.dumps({"TMaestro": {"Chave": str(ch), "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
  corpo = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
  for t in range(4):
   try:
    r = requests.put(HOST + "/Maestro", data=corpo.encode("utf-8"), headers=H(), timeout=120)
    if r.status_code == 200 and "erro" not in r.text[:60].lower():
     return
   except Exception:
    pass
   time.sleep(1.5 + t)
  raise Falha("a plataforma recusou a gravacao do fluxo")

 def trocar(par, reverso):
  ch = achar_chave(par); nb = str(par.get("bloco") or "")
  tm, fl = pull(ch)
  bl = ler_bloco(fl, nb); atual = bl["jsonata"]
  mas, mapa = mascarar(atual)
  esperado = str(par.get("sha_atual" if reverso else "sha_base") or "")
  if not esperado or sha(mas) != esperado:
   raise Falha("o codigo do bloco mudou desde a proposta (hash diferente); gere a proposta de novo")
  novo_mas = editar(mas, par.get("edits"), reverso)
  if editar(novo_mas, par.get("edits"), not reverso) != mas:
   raise Falha("edicao nao reversivel; recusada")
  tipo = tipo_bloco(atual)
  validar(mas, novo_mas, tipo, mapa)
  novo = desmascarar(novo_mas, mapa)
  antes_cfg = json.loads(json.dumps(fl))
  bl["jsonata"] = novo
  outros = [x for x in fl["config"] if x.get("name") != nb]
  put(ch, fl)
  tm2, fl2 = pull(ch)
  b2 = ler_bloco(fl2, nb)
  if b2["jsonata"] != novo:
   raise Falha("conferencia apos gravar falhou (o bloco gravado difere)")
  if [x for x in fl2["config"] if x.get("name") != nb] != outros or fl2.get("tree") != antes_cfg.get("tree") or fl2.get("constants") != antes_cfg.get("constants"):
   raise Falha("conferencia apos gravar falhou (outros blocos ou constantes diferentes)")
  return {"ok": "S", "chave": ch, "maestro": tm.get("Nome"), "bloco": nb, "sha_antes": sha(mas), "sha_depois": sha(novo_mas),
          "tamanho_antes": len(atual), "tamanho_depois": len(novo), "ticket": str(par.get("ticket") or "")[:20],
          "em": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() - 3 * 3600))}

 try:
  acao, par = autenticar()
  a = memoria.get("PARSE_Authorization") or {}
  TK["t"] = str((a.get("Authorization") if isinstance(a, dict) else "") or "").strip()
  if not TK["t"]:
   raise Falha("token do ambiente indisponivel (CRON_comprai_auth)")
  if acao == "info":
   return {"ok": "S", "versao": VERSAO, "prefixo": PREFIXO}
  if acao == "fix_aplicar":
   return trocar(par, False)
  if acao == "fix_desfazer":
   return trocar(par, True)
  return {"ok": "N", "erro": "acao desconhecida"}
 except Falha as e:
  return {"ok": "N", "erro": str(e)}
 except Exception as e:
  return {"ok": "N", "erro": "erro interno: " + str(e)[:200]}
resultado = logica(memoria)
