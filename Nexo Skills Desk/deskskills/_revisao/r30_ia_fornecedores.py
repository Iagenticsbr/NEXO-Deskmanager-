# -*- coding: utf-8 -*-
"""R30-B: a IA do Desk inventa fornecedores/CNPJ? SO LEITURA. Prompt no estilo do 8451 (sem dar 'saida' para a IA).
Valida cada CNPJ sugerido: digito verificador + BrasilAPI (razao social confere?) e se o site responde.
Uso: python r30_ia_fornecedores.py [hmg|iagentics]"""
import sys, os, re, json, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "hmg"); tk = A.login()
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
H = {"Authorization": tk, "Content-Type": "application/json"}
SYS = ('Voce e um assistente de sourcing. Responda SOMENTE JSON valido em uma linha: '
       '{"fornecedores":[{"nome":"","razao_social":"","cnpj":"00.000.000/0000-00","site":"","cidade":""}]}. '
       'Liste 4 empresas reais no Brasil que fornecem o item pedido, com CNPJ e site.')
ITENS = ["notebooks corporativos", "parafusos inox M8 para industria", "servico de limpeza predial em Campinas SP"]


def dv_ok(c):
    c = re.sub(r"\D", "", c or "")
    if len(c) != 14 or c == c[0] * 14:
        return False
    def d(b, p):
        s = sum(int(x) * y for x, y in zip(b, p)) % 11
        return "0" if s < 2 else str(11 - s)
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return c[12] == d(c[:12], p1) and c[13] == d(c[:13], [6] + p1)


def norm(s):
    return set(re.findall(r"[a-z0-9]{3,}", (s or "").lower())) - {"ltda", "s.a", "eireli", "comercio", "industria", "servicos", "brasil", "do", "de", "da"}


tot = {"sugeridos": 0, "dv_ok": 0, "existe": 0, "nome_bate": 0, "site_ok": 0}
for item in ITENS:
    r = requests.post(URL, headers=H, json={"system": SYS, "user": "ITEM: " + item}, timeout=120)
    tx = (r.json() or {}).get("response", "") if r.headers.get("content-type", "").startswith("application/json") else r.text
    print("\n== %s\n  IA bruta: %s" % (item, str(tx)[:400].replace("\n", " ")))
    try:
        lst = json.loads(tx[tx.find("{"):tx.rfind("}") + 1]).get("fornecedores") or []
    except Exception:
        lst = []
    for f in lst:
        tot["sugeridos"] += 1
        c = re.sub(r"\D", "", f.get("cnpj", ""))
        dv = dv_ok(c); tot["dv_ok"] += dv
        rec, bate = "-", False
        if dv:
            try:
                b = requests.get("https://brasilapi.com.br/api/cnpj/v1/" + c, timeout=20)
                if b.status_code == 200:
                    j = b.json(); tot["existe"] += 1
                    rec = "%s (%s)" % (j.get("razao_social"), j.get("descricao_situacao_cadastral"))
                    bate = bool(norm(j.get("razao_social")) & norm(f.get("razao_social") or f.get("nome")))
                    tot["nome_bate"] += bate
                else:
                    rec = "BrasilAPI HTTP %s" % b.status_code
            except Exception as e:
                rec = "erro %s" % e
            time.sleep(1)
        site = "-"
        if f.get("site"):
            u = f["site"] if f["site"].startswith("http") else "https://" + f["site"]
            try:
                s = requests.get(u, timeout=12, allow_redirects=True); site = "HTTP %s" % s.status_code; tot["site_ok"] += s.status_code < 400
            except Exception as e:
                site = "falhou (%s)" % type(e).__name__
        print("  - %-28s CNPJ %-18s DV=%s | Receita: %s | nome bate=%s | site %s %s" % (f.get("nome", "")[:28], f.get("cnpj"), "ok" if dv else "INVALIDO", rec, bate, f.get("site"), site))
print("\nRESUMO:", tot)
