# -*- coding: utf-8 -*-
"""R25: teste ao vivo do convite recusado no Sourcing (sem gravar nada: so casos que o PARSE recusa antes de criar).
Casos: (1) e-mail invalido; (2) fornecedor NOVO sem descricao (igual ao FORN-02 de 09/10 que gerou o 553).
Confere: resposta ok=N com o motivo; log da execucao SEM HTTP_Enviar_Convite_RFQ/Copia_Rastreio e com FALSE_Convite_OK;
nenhum registro na Table 6 para a RFQ ficticia. Opcional: saude_maestro pelo agente do Nexo Manager.
Uso: python r25_teste_convite.py iagentics|hmg"""
import sys, os, re, json, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb(sys.argv[1]); A.login()
chave = [m["Chave"] for m in A.lista("/Maestro") if m.get("Nome") == "RFQ - Sourcing de Fornecedores (IA)"][0]
d, f = A.pull(chave)
url = d["TMaestro"]["Token"]
assert url.startswith("http"), "url do webhook inesperada"
sfx = hex(int(time.time()))[2:].upper()[:6]
H = {"Authorization": A.tok, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}
casos = [
    ("email invalido", {"email": "sem-arroba"}, "email_invalido"),
    ("novo sem descricao", {"email": "conv%s@teste.local" % sfx.lower()}, "descricao_obrigatoria"),
]
falhas = 0
for nome, extra, esperado in casos:
    corpo = {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "", "nome": "[TESTE R25] Convite " + sfx,
             "motivo": "", "chaveRFQ": "RFQ-NAOEXISTE-" + sfx, "chaveRC": "RC-NAOEXISTE", "item": "x", "qtd": "1"}
    corpo.update(extra)
    r = requests.post(url, json=corpo, timeout=170)
    try:
        j = r.json()
    except Exception:
        j = {"raw": r.text[:200]}
    ok = str(j.get("ok")) == "N" and str(j.get("erro")).startswith(esperado) and "|" not in str(j.get("erro")) and j.get("success") != "true"
    print("[%s] HTTP %s resposta=%s -> %s" % (nome, r.status_code, json.dumps(j, ensure_ascii=False)[:220], "OK" if ok else "FALHOU"))
    falhas += 0 if ok else 1
    time.sleep(4)
    lg = requests.post(A.host + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % chave, headers=H).json()
    desc = (lg["root"][0].get("Descricao") or "").replace("\\/", "/")
    u = [l for l in re.findall(r'href="([^"]+)"', desc) if "log.info" in l][0]
    txt = re.sub(r"\s+", " ", requests.get(u, timeout=20).text)
    sem_smtp = "HTTP_Enviar_Convite_RFQ" not in txt and "HTTP_Enviar_Copia_Rastreio" not in txt
    pelo_false = "FALSE_Convite_OK" in txt
    print("   log %s %s: sem SMTP=%s, FALSE_Convite_OK=%s | %s" % (lg["root"][0].get("Data"), lg["root"][0].get("Hora"), sem_smtp, pelo_false, txt[txt.find("PARSE_Provisionar"):][:260]))
    falhas += 0 if (sem_smtp and pelo_false) else 1
t6 = requests.post("https://api.desk.ms/TablesMaestro6/lista", headers={"Authorization": A.tok, "Content-Type": "application/json"},
                   json={"Pesquisa": "RFQ-NAOEXISTE-" + sfx, "Ativo": "1"}, timeout=60).json().get("root") or []
sujos = [x for x in t6 if sfx in str(x.get("Campo26"))]
print("Table 6 com a RFQ ficticia:", len(sujos)); falhas += len(sujos)
print("RESULTADO:", "OK" if not falhas else "%d falha(s)" % falhas)
sys.exit(1 if falhas else 0)
