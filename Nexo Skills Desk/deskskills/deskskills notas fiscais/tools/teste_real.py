# -*- coding: utf-8 -*-
"""Testes AO VIVO do Nexo Spend NF sem dados ficticios.
 A) acesso e assinaturas internas   B) certificado A1 / SEFAZ (casos negativos com certificados gerados aqui e descartados)
 C) MIA                             D) notas reais: tudo que estiver em notas_reais/ (XML, PDF, ZIP) e enviado como Upload
 E) pagina publicada (identidade do Nexo, MIA, aba Certificado)
Nada de demonstracao e gravado: os certificados de teste sao recusados pelo proprio servico (sem CNPJ / senha errada).
Uso: python tools/teste_real.py [--sem-envio]"""
import os, sys, json, time, base64, zipfile, io, hmac, hashlib, datetime, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local import Local
from dm import RAIZ
L = Local()
ADM = L.ticket("4", "4")
U = L.urls
falhas, avisos = [], []


def call(m, acao, tk=ADM, **k):
    corpo = dict(k, acao=acao)
    if tk is not None:
        corpo["ticket"] = tk
    for t in range(3):
        try:
            j = requests.post(U[m], json=corpo, timeout=240).json()
            return j.get("resultado", j) if isinstance(j, dict) and isinstance(j.get("resultado"), dict) else j
        except Exception as e:
            err = str(e)[:100]
            time.sleep(2)
    return {"ok": "N", "erro": "http: " + err}


def ok(cond, msg):
    print(("OK   " if cond else "FALHA") + " " + msg, flush=True)
    if not cond:
        falhas.append(msg)


def pfx_teste(cn, senha, com_chave=True):
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    agora = datetime.datetime.now(datetime.timezone.utc)
    c = x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(k.public_key()).serial_number(x509.random_serial_number()) \
        .not_valid_before(agora - datetime.timedelta(days=1)).not_valid_after(agora + datetime.timedelta(days=30)).sign(k, hashes.SHA256())
    return base64.b64encode(pkcs12.serialize_key_and_certificates(b"teste", k if com_chave else None, c, None,
                                                                  serialization.BestAvailableEncryption(senha.encode()))).decode()


print("== A) acesso")
ok(call("api", "sessao", tk=None).get("ok") == "N", "API sem ticket e recusada")
ruim = ADM[:-4] + ("0000" if not ADM.endswith("0000") else "1111")
ok(call("api", "sessao", tk=ruim).get("ok") == "N", "ticket adulterado e recusado")
ok(call("api", "sessao", tk=L.ticket("4", "4", int(time.time()) - 10)).get("ok") == "N", "ticket vencido e recusado")
U["cert"] = U["certificado"]
ok(call("cert", "cert_status", tk=None).get("ok") == "N", "Certificado e SEFAZ sem ticket e recusado")
ok(call("cert", "cron", tk=None, chave="x" * 64).get("ok") == "N", "cron da SEFAZ com chave errada e recusado")
chave_cron = hmac.new(L.sg["segredo"].encode(), b"cron-sefaz", hashlib.sha256).hexdigest()
r = call("cert", "cron", tk=None, chave=chave_cron)
ok(r.get("ok") == "S", "cron da SEFAZ com a chave certa responde: %s" % (r.get("mensagem") or r.get("erro")))
ok(call("recebimento", "interno_xml", tk=None, ts=str(int(time.time())), sig="0" * 64, conteudo="PHg+PC94Pg==").get("ok") == "N", "entrada interna de XML sem assinatura valida e recusada")
ok(call("motor", "interno", tk=None, chave="x").get("ok") == "N", "recalculo interno com chave errada e recusado")
r = requests.post(U["interface"], json={"operador_cod": "4"}, timeout=90).json()
r = r.get("resultado", r) if isinstance(r.get("resultado"), dict) else r
html = base64.b64decode(r.get("base64") or "").decode("utf-8", "ignore")
tk_space = html.split('var TICKET="', 1)[1].split('"', 1)[0] if 'var TICKET="' in html else ""
ok(tk_space.startswith("4|4|"), "aba do Space (so operador_cod, sem perfil_cod) reconhece o administrador: ticket %s..." % tk_space[:6])
tk_n = requests.post(U["interface"], json={}, timeout=90).json()
tk_n = tk_n.get("resultado", tk_n) if isinstance(tk_n.get("resultado"), dict) else tk_n
ok('var TICKET=""' in base64.b64decode(tk_n.get("base64") or "").decode("utf-8", "ignore"), "pagina aberta fora do Desk nao recebe ticket")
TSEM = L.ticket("90009", "6")
ok(call("api", "sessao", tk=TSEM).get("ok") == "N", "operador sem perfil no app nao entra")

print("== B) certificado A1 e SEFAZ")
s = call("cert", "cert_status")
ok(s.get("ok") == "S", "status do certificado: %s" % ("cadastrado " + s.get("cnpj_fmt", "") if s.get("tem_certificado") else "nenhum cadastrado"))
ok(call("cert", "cert_status", tk=TSEM).get("ok") == "N", "status do certificado barrado para quem nao tem perfil")
tem_cert = s.get("tem_certificado")
if not tem_cert:
    ok("certificado" in (call("cert", "buscar_agora").get("erro") or "").lower(), "buscar agora sem certificado explica o que falta")
r = call("cert", "cert_salvar", pfx="bm9wZQ==", senha="x")
ok(r.get("ok") == "N", "arquivo que nao e certificado e recusado: %s" % r.get("erro"))
r = call("cert", "cert_salvar", pfx=pfx_teste("TESTE SEM CNPJ", "abc123"), senha="errada")
ok(r.get("ok") == "N" and "senha" in (r.get("erro") or "").lower(), "senha errada e recusada: %s" % r.get("erro"))
r = call("cert", "cert_salvar", pfx=pfx_teste("TESTE SEM CNPJ", "abc123"), senha="abc123")
ok(r.get("ok") == "N" and "cnpj" in (r.get("erro") or "").lower(), "certificado sem CNPJ (nao e e-CNPJ) e recusado: %s" % r.get("erro"))
s2 = call("cert", "cert_status")
ok(s2.get("tem_certificado") == tem_cert and (s2.get("certificado") or {}).get("cnpj") == (s.get("certificado") or {}).get("cnpj"), "testes negativos nao alteraram o certificado cadastrado")
if tem_cert:
    r = call("cert", "buscar_agora")
    ok(r.get("ok") == "S", "busca real na SEFAZ/ADN: %s" % (r.get("mensagem") or r.get("erro")))
    for l in (r.get("log") or [])[:6]:
        print("      %s %s: %s" % (l["q"], l["f"], l["t"]))
else:
    avisos.append("Busca real na SEFAZ nao testada: falta o certificado A1 (Configuracoes > Certificado e SEFAZ).")

print("== D) notas reais")
pasta = os.path.join(RAIZ, "notas_reais")
arqs = []
if os.path.isdir(pasta):
    for n in sorted(os.listdir(pasta)):
        p = os.path.join(pasta, n)
        ext = n.lower().rsplit(".", 1)[-1]
        if ext == "zip":
            with zipfile.ZipFile(p) as zf:
                for i in zf.namelist():
                    e2 = i.lower().rsplit(".", 1)[-1]
                    if e2 in ("xml", "pdf", "png", "jpg", "jpeg"):
                        arqs.append((os.path.basename(i), e2, zf.read(i)))
        elif ext in ("xml", "pdf", "png", "jpg", "jpeg"):
            arqs.append((n, ext, open(p, "rb").read()))
res = {}
if arqs and "--sem-envio" not in sys.argv:
    from concurrent.futures import ThreadPoolExecutor
    TK2 = L.ticket("4", "4", int(time.time()) + 7200)

    def env(a):
        nome, ext, b = a
        fm = {"xml": "xml", "pdf": "pdf"}.get(ext, "imagem")
        j = call("recebimento", "enviar", tk=TK2, formato=fm, nome=nome, conteudo=base64.b64encode(b).decode())
        return j.get("resultado") or ("erro: " + str(j.get("erro"))[:80])
    with ThreadPoolExecutor(max_workers=4) as ex:
        for x in ex.map(env, arqs):
            res[x] = res.get(x, 0) + 1
    print("      enviados %d arquivo(s): %s" % (len(arqs), res))
    ok(not [k for k in res if k.startswith("erro")], "nenhum arquivo real deu erro tecnico no envio")
    print("      recalculo:", (call("motor", "recalcular", forcar="S").get("mensagem")))
elif not arqs:
    avisos.append("Pasta notas_reais/ vazia: coloque XML/ZIP/PDF reais para o teste com notas.")
ses = call("api", "sessao")
p = call("api", "painel", periodo={"meses": 24})
n_notas = ses.get("contadores", {}).get("notas", 0)
print("      banco de notas: %d nota(s) · gasto 24 meses %s %.2f · %d fornecedor(es)" % (n_notas, p.get("moeda"), (p.get("kpis") or {}).get("gasto", 0), (p.get("kpis") or {}).get("fornecedores", 0)))
if n_notas:
    ns = call("api", "notas", aba="todas", pagina=0)
    ok(ns.get("ok") == "S" and ns["contadores"]["todas"] == n_notas, "banco de notas lista %d nota(s)" % ns.get("contadores", {}).get("todas", 0))
    origens = set(o for n in ns["notas"] for o in (n.get("origens") or []))
    ok("Demonstracao" not in origens and "Demonstração" not in origens, "nenhuma nota de demonstracao no banco (origens: %s)" % ", ".join(sorted(origens)))
    soma = sum(c["valor"] for c in p["categorias"])
    ok(abs(soma - p["kpis"]["gasto"]) < 1, "soma das categorias (%.2f) = gasto total (%.2f)" % (soma, p["kpis"]["gasto"]))
    nt = call("api", "nota", k=ns["notas"][0]["k"])
    ok(nt.get("ok") == "S" and nt.get("itens") is not None, "detalhe da nota real abre com %d item(ns)" % len(nt.get("itens") or []))

print("== C) MIA")
h = call("api", "mia")
ok(h.get("ok") == "S" and "home" in h, "tela inicial da MIA carrega (%d cartoes, vazio=%s)" % (len((h.get("home") or {}).get("cards") or []), (h.get("home") or {}).get("vazio")))
ok(any("Gasto" in k["rot"] for k in (h.get("home") or {}).get("kpis") or []), "KPIs da MIA com moeda e periodo")
for q in ("Quanto gastei nos ultimos 12 meses?", "Quem sao meus maiores fornecedores?", "Quais oportunidades de economia voce ve?"):
    t0 = time.time()
    r = call("api", "mia", pergunta=q, historico=[])
    ok(r.get("ok") == "S" and len(r.get("resposta") or "") > 20, "MIA responde '%s' em %.0fs (fonte: %s)" % (q, time.time() - t0, r.get("fonte")))
    print("      > " + (r.get("resposta") or r.get("erro") or "")[:260].replace("\n", " "))
    if n_notas and "fornecedores" in q:
        ok(any(b["tipo"] == "tabela" for b in r.get("blocos") or []), "pergunta sobre fornecedores traz a tabela calculada das notas")
r = call("api", "mia", tk=TSEM, pergunta="quanto gastei?")
ok(r.get("ok") == "N", "MIA barrada para quem nao tem perfil")

print("== E) pagina publicada")
for marca, desc in (("Hanken Grotesk", "fonte do Nexo"), ("miaView", "tela inicial MIA"), ("telaCert", "aba Certificado e SEFAZ"), ("#0237FF", "azul do Nexo"),
                    ("Marcar como demonstra", None)):
    if desc:
        ok(marca in html, "pagina tem " + desc)
    else:
        ok(marca not in html, "pagina nao oferece mais 'marcar como demonstracao'")
print("\n%d falha(s)" % len(falhas))
for a in avisos:
    print("PENDENTE: " + a)
