# -*- coding: utf-8 -*-
"""Verificacoes ao vivo: chave do cron, negativas de acesso, PDF (OCR) de uma nota ja existente (deve virar 'ja_existia') e PDF de nota nova."""
import os, sys, json, base64, hmac, hashlib, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local import Local
from dm import RAIZ
from pdfmin import pdf_texto
L = Local()
sg = L.sg


def post(m, corpo):
    j = requests.post(L.urls[m], json=corpo, timeout=180).json()
    return j


ch = hmac.new(sg["segredo"].encode(), b"cron", hashlib.sha256).hexdigest()
r = post("motor", {"acao": "cron", "chave": ch})
print("cron:", r.get("ok"), r.get("mensagem") or r.get("erro"))
print("cron chave errada:", post("motor", {"acao": "cron", "chave": "x"}).get("erro"))
print("api sem ticket:", post("api", {"acao": "painel"}).get("erro"))
tk = L.ticket("4", "4")
print("ticket adulterado:", post("api", {"acao": "painel", "ticket": tk[:-1] + ("0" if tk[-1] != "0" else "1")}).get("erro"))
print("ticket vencido:", post("api", {"acao": "painel", "ticket": L.ticket("4", "4", int(time.time()) - 10)}).get("erro"))
print("operador sem perfil:", post("api", {"acao": "painel", "ticket": L.ticket("99999", "6")}).get("erro"))
print("ocr sem assinatura:", post("ocr", {"tipo": "pdf", "conteudo": "abc" * 10}))
gab = json.load(open(os.path.join(RAIZ, "exemplos", "gabarito.json"), encoding="utf-8"))
g = gab["notas"][1]
ch44 = g["chave"]
linhas = ["DANFE - DOCUMENTO AUXILIAR DA NOTA FISCAL ELETRONICA", "CHAVE DE ACESSO " + " ".join(ch44[i:i + 4] for i in range(0, 44, 4)),
          "EMITENTE Contract Packaging Embalagens Ltda CNPJ 11.222.333/0001-81", "DESTINATARIO Industria Demo Nexo Ltda CNPJ " + gab["cliente"]["cnpj"],
          "VALOR TOTAL DA NOTA " + ("%.2f" % g["total"]).replace(".", ",")]
t = time.time()
r = post("recebimento", {"acao": "enviar", "formato": "pdf", "nome": "danfe_duplicada.pdf", "conteudo": pdf_texto(linhas), "ticket": tk, "demo": "S"})
print("PDF da mesma nota (%.1fs):" % (time.time() - t), r.get("resultado"), r.get("mensagem"), (r.get("nota") or {}).get("status"))
linhas2 = ["NOTA FISCAL DE SERVICO ELETRONICA - NFS-e", "Numero 778 Data de emissao 02/10/2026", "PRESTADOR Limpa Bem Servicos Ltda CNPJ 33.000.167/0001-01",
           "TOMADOR Industria Demo Nexo Ltda CNPJ " + gab["cliente"]["cnpj"], "Servico: limpeza e conservacao mensal do escritorio", "Quantidade 1 Valor 3.200,00",
           "VALOR TOTAL DO SERVICO 3.200,00"]
t = time.time()
r = post("recebimento", {"acao": "enviar", "formato": "pdf", "nome": "nfse_limpeza.pdf", "conteudo": pdf_texto(linhas2), "ticket": tk, "demo": "S"})
print("PDF nota nova (%.1fs):" % (time.time() - t), r.get("resultado"), r.get("mensagem"), json.dumps(r.get("nota"), ensure_ascii=False)[:300])
