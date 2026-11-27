# -*- coding: utf-8 -*-
"""Cria/atualiza a aba 'DeskMail' no Space (igual a aba 'Nexo': NomeAbaOper, Modal 9), apontando para o
Maestro 'DeskMail - Aba do Space'. Nao altera as outras abas (confere antes e depois). Idempotente.
Pre-requisito: python tools/deploy.py space --apply [--amb=hmg]
Uso: python tools/criar_aba_space.py [--amb=hmg] [--ordem=3]"""
import os, sys, json, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, ESTADO, carregar, salvar

ORDEM = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--ordem=")), "3")
TIT = "DeskMail - Space"
ABA = "DeskMail"
st = carregar(ESTADO)
assert "space" in st.get("maestros", {}), "publique antes o Maestro da aba: python tools/deploy.py space --apply"
A = Amb(); A.login()


def abas():
    out = {}
    for e in A.lista("/EmbedMaestro", "Titulo"):
        d = A.um("/EmbedMaestro", e["Chave"]).get("TEmbedMaestro") or {}
        if d.get("NomeAbaOper"):
            out[str(e["Chave"])] = (d.get("NomeAbaOper"), str(d.get("OrdemAbaOper")), str(d.get("CodMaestro")))
    return out


antes = abas()
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
emb = {"Chave": st.get("embed_space") or (str(ex[0]["Chave"]) if ex else ""), "Titulo": TIT, "CodMaestro": st["maestros"]["space"],
       "NomeMenuPortal": "", "NomeMenuPortalEnUs": "", "NomeMenuPortalEs": "", "OrdemMenuPortal": "",
       "NomeMenuOper": "", "NomeMenuOperEnUs": "", "NomeMenuOperEs": "", "OrdemMenuOper": "",
       "App": "Panel", "NomeAbaOper": ABA, "NomeAbaOperEnUs": ABA, "NomeAbaOperEs": "", "OrdemAbaOper": ORDEM, "Modal": "9"}
c, resp = A.raw("PUT", "/EmbedMaestro", "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": emb}, ensure_ascii=False), safe="") + "&Menu=EmbedMaestro&App=Panel")
print("embed:", c, resp[:80])
ex = [e for e in A.lista("/EmbedMaestro", "Titulo") if e.get("Titulo") == TIT]
assert ex, "embed nao criado"
st["embed_space"] = str(ex[0]["Chave"]); salvar(ESTADO, st)
depois = abas()
print("aba %s: %s" % (st["embed_space"], depois.get(st["embed_space"])))
for k, v in antes.items():
    if k != st["embed_space"]:
        assert depois.get(k) == v, "aba %s mudou: %s -> %s" % (k, v, depois.get(k))
        print("inalterada %s: %s" % (k, v))
