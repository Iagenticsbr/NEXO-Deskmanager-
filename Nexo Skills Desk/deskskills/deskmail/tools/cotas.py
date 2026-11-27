# -*- coding: utf-8 -*-
"""Mostra o rodape (contratado/consumo) das listas de Maestros, Tables, Embeds e Crons. Somente leitura."""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb
A = Amb(); A.login()
for cam in ("/Maestro", "/TablesCMaestro", "/EmbedMaestro", "/CronMaestro"):
    for ativo in ("1", "0"):
        r = A.post(cam + "/lista", {"Pesquisa": "", "Ativo": ativo, "Ordem": []}, App="Panel", Mobile="false")
        rod = re.sub(r"<[^>]+>", " ", str(r.get("rodape") or ""))
        print("%-16s Ativo=%s total=%s rodape=%s" % (cam, ativo, r.get("total"), " ".join(rod.split())[:200]))
        if ativo == "0":
            print("    inativos:", [(x.get("Chave"), x.get("Titulo") or x.get("Nome")) for x in r.get("root") or []][:20])
