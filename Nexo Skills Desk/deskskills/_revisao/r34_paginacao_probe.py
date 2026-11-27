# -*- coding: utf-8 -*-
"""R34 (SO LEITURA): descobre se /Maestro/lista e /TablesCMaestro/lista paginam (start/limit/page) e quantos itens o
metodo do Migrador (5 ordenacoes) deixa de fora. Nao grava nada."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb

A = amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics")
base = {"Pesquisa": "", "Ativo": "1", "Ordem": [{"Coluna": "Chave", "Direcao": "true"}]}

def chaves(r):
    return [x.get("Chave") for x in (r.get("root") or [])]

for cam in ("/Maestro", "/TablesCMaestro", "/EmbedMaestro", "/CronMaestro"):
    r0 = A.post(cam + "/lista", base, App="Panel", Mobile="false")
    print(cam, "total:", r0.get("total"), "n:", len(r0.get("root") or []), "primeiras:", chaves(r0)[:3])
    for nome, dd, ff in (
        ("form start/limit/page", {}, {"start": "15", "limit": "15", "page": "2"}),
        ("form limit=200", {}, {"start": "0", "limit": "200", "page": "1"}),
        ("dados Pagina=2", {"Pagina": 2}, {}),
        ("dados Inicio=15", {"Inicio": 15}, {}),
        ("dados Limite=200", {"Limite": 200}, {}),
        ("form Pagina=2", {}, {"Pagina": "2"}),
    ):
        d = dict(base); d.update(dd)
        try:
            r = A.post(cam + "/lista", d, App="Panel", Mobile="false", **ff)
            print("   ", nome, "-> n:", len(r.get("root") or []), "primeiras:", chaves(r)[:3])
        except Exception as e:
            print("   ", nome, "ERRO", str(e)[:120])

# metodo do Migrador (lista_toda) x total
def lista_toda(cam, campo):
    v = {}
    for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
              [{"Coluna": campo, "Direcao": "true"}], [{"Coluna": campo, "Direcao": "false"}]):
        r = A.post(cam + "/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false")
        for x in r.get("root") or []:
            v[str(x.get("Chave"))] = x.get(campo)
    return v

for cam, campo in (("/Maestro", "Nome"), ("/TablesCMaestro", "Titulo"), ("/EmbedMaestro", "Titulo"), ("/CronMaestro", "Nome")):
    v = lista_toda(cam, campo)
    tot = A.post(cam + "/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false").get("total")
    print("MIGRADOR VE", cam, len(v), "de", tot)

# Pesquisa por nome alcanca os que faltam?
for termo in ("Nexo", "NexoSpend", "Agente"):
    r = A.post("/Maestro/lista", {"Pesquisa": termo, "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false")
    print("PESQUISA", termo, "total:", r.get("total"), [(x.get("Chave"), x.get("Nome")) for x in r.get("root") or []])
