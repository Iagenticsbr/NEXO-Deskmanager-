"""IAG-41 — MIA para criar templates de e-mail da RFQ. Maestro 8495, acao GerarTemplateEmail.
Modos:
 - gerar: a partir de uma frase (descricao) gera assunto + corpo HTML com as variaveis obrigatorias
   ({fornecedor},{rfq},{link},{prazo}) e o bloco de resposta direta (IAG-180).
 - melhorar: recebe um corpo e sugere melhorias de clareza/tom (mantendo variaveis e o bloco IAG-180).
IA via integrations.desk.ms com fallback por regra (sempre devolve algo valido). Garante que o resultado
contem {link}, as variaveis obrigatorias e o bloco de resposta direta.
Padrao: 1a linha '#python,resultado!'; aninhado em logica(memoria); 1 espaco de indentacao.
"""

GERAR = r'''#python,resultado!
def logica(memoria):
 import json, requests
 b = memoria.get("BEGIN_init", {})
 H = {"Authorization": memoria.get("PARSE_Authorization", {}).get("Authorization", ""), "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "assunto": "", "corpo": "", "fonte": "regra", "avisos_json": "[]"}
 REPLY = "Para falar com o comprador, basta responder a este e-mail."
 VARS_OBR = ["{fornecedor}", "{rfq}", "{link}"]
 def _garante(corpo, assunto):
  avisos = []
  c = corpo or ""
  if "{link}" not in c:
   c = c + "\n<p><a href=\"{link}\">Acessar a proposta</a></p>"
   avisos.append("Link da proposta ({link}) inserido automaticamente.")
  for v in ("{fornecedor}", "{rfq}"):
   if v not in c and v not in (assunto or ""):
    avisos.append("Variavel obrigatoria ausente: " + v + " (inclua no texto).")
  if REPLY.lower() not in c.lower():
   c = c + "\n<p style=\"margin-top:14px;padding:10px 12px;background:#F7F9FE;border-radius:8px;font-size:13px;\">" + REPLY + "</p>"
   avisos.append("Bloco de resposta direta (IAG-180) inserido automaticamente.")
  return c, avisos
 def _fallback(desc):
  a = "Cotacao {rfq} - solicitacao de proposta"
  c = ("<p>Ola, <b>{fornecedor}</b>!</p>"
   "<p>Convidamos voce a participar da cotacao <b>{rfq}</b>." + (" " + str(desc)[:200] if desc else "") + "</p>"
   "<p>Por favor, envie sua proposta ate <b>{prazo}</b> pelo link abaixo:</p>"
   "<p><a href=\"{link}\">Acessar e responder a proposta</a></p>")
  return a, c
 try:
  modo = str(b.get("modo", "gerar")).strip().lower()
  desc = str(b.get("descricao", "")).strip()
  corpo_in = str(b.get("corpo", "")).strip()
  assunto_in = str(b.get("assunto", "")).strip()
  if modo == "melhorar" and not corpo_in:
   out["erro"] = "informe o corpo a melhorar"
   return out
  if modo == "gerar" and not desc:
   out["erro"] = "descreva o e-mail em uma frase"
   return out
  assunto, corpo = (assunto_in, corpo_in)
  try:
   if modo == "melhorar":
    prompt = ("Melhore a clareza e o tom (profissional, cordial, objetivo) deste e-mail de cotacao, mantendo "
     "as variaveis entre chaves (ex.: {fornecedor}, {rfq}, {link}, {prazo}) e o bloco que pede para o fornecedor "
     "responder direto ao e-mail. Assunto atual: " + assunto_in + ". Corpo (HTML): " + corpo_in
     + ". Responda SOMENTE JSON: {\"assunto\":\"..\",\"corpo\":\"..HTML..\"}")
   else:
    prompt = ("Crie um e-mail de cotacao (RFQ) para fornecedor a partir desta descricao: '" + desc + "'. "
     "Use HTML simples. Inclua obrigatoriamente as variaveis {fornecedor}, {rfq}, {prazo} e um link {link} para a "
     "proposta, e um bloco pedindo para o fornecedor responder direto a este e-mail. "
     "Responda SOMENTE JSON: {\"assunto\":\"..\",\"corpo\":\"..HTML..\"}")
   ria = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H,
    json={"system": "Responda somente JSON valido, em portugues do Brasil.", "user": prompt}, timeout=90)
   txt = (ria.json() or {}).get("response", "")
   ini, fim = txt.find("{"), txt.rfind("}")
   ja = json.loads(txt[ini:fim + 1]) if ini > -1 else {}
   if ja and (ja.get("corpo") or ja.get("assunto")):
    assunto = str(ja.get("assunto") or assunto_in or "Cotacao {rfq}")[:150]
    corpo = str(ja.get("corpo") or corpo_in)
    out["fonte"] = "ia"
  except Exception:
   out["fonte"] = "regra"
  if out["fonte"] != "ia" or not corpo:
   if modo == "melhorar":
    assunto = assunto_in or "Cotacao {rfq}"
    corpo = corpo_in
   else:
    assunto, corpo = _fallback(desc)
   out["fonte"] = "regra"
  corpo, avisos = _garante(corpo, assunto)
  if not assunto:
   assunto = "Cotacao {rfq} - solicitacao de proposta"
  out.update({"ok": "S", "assunto": assunto, "corpo": corpo, "avisos_json": json.dumps(avisos, ensure_ascii=False)})
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''


# acao de validacao pura (sem IA) usada no save
VALIDAR = r'''#python,resultado!
def logica(memoria):
 import json
 b = memoria.get("BEGIN_init", {})
 out = {"ok": "N", "erro": "", "valido": "N", "faltando_json": "[]"}
 REPLY = "Para falar com o comprador, basta responder a este e-mail."
 try:
  corpo = str(b.get("corpo", "") or "")
  assunto = str(b.get("assunto", "") or "")
  tudo = (assunto + "\n" + corpo)
  faltando = []
  if "{link}" not in corpo:
   faltando.append("link da proposta ({link})")
  for v in ("{fornecedor}", "{rfq}"):
   if v not in tudo:
    faltando.append("variavel " + v)
  if REPLY.lower() not in corpo.lower():
   faltando.append("bloco de resposta direta (responder a este e-mail)")
  out["valido"] = "S" if not faltando else "N"
  out["faltando_json"] = json.dumps(faltando, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''


if __name__ == "__main__":
    for nm, src in (("GerarTemplateEmail", GERAR), ("ValidarTemplateEmail", VALIDAR)):
        compile(src.split("\n", 1)[1], "<%s>" % nm, "exec")
        print("compile OK: %-22s %6d bytes" % (nm, len(src)))
