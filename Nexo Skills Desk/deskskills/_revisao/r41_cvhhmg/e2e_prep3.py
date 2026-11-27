# -*- coding: utf-8 -*-
"""SO LEITURA: efeitos externos (chamados / e-mail) nos Maestros usados pelo E2E no cvhhmg + SMTP configurado?"""
import sys, json, re, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
C = Amb("cvhhmg"); C.login()
for ch in ("98270", "98275", "98276", "98277", "98283", "98269"):
    d, f = C.pull(ch)
    s = json.dumps(f, ensure_ascii=False).replace('\\"', '"').replace("\\n", "\n")
    nome = d["TMaestro"].get("Nome")
    ach = sorted(set(re.findall(r'/Chamados[\w/]*', s)))
    smtp = len(re.findall(r'(?i)smtp', s)); env = len(re.findall(r'(?i)enviar_email|send_mail|sendmail|SMTP_SSL|starttls', s))
    http_blocks = [b.get("name") for b in f.get("config", []) if str(b.get("name", "")).startswith("HTTP")]
    print(ch, nome, "| chamados:", ach, "| smtp refs:", smtp, env, "| HTTP blocos:", http_blocks[:12])
for t in (13,):
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % t, headers={"Authorization": C.tok, "Content-Type": "application/json"}, json={"Pesquisa": "", "Ativo": "1"}, timeout=60).json()
    print("Table", t, "(SMTP) linhas:", r.get("total"), [ {k: ("***" if "senha" in k.lower() or "pass" in str(v).lower() else v) for k, v in x.items() if k in ("Chave", "Campo26", "Campo27", "Campo28")} for x in (r.get("root") or [])][:3])
