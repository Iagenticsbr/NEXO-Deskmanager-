# -*- coding: utf-8 -*-
"""Procura o que faz a plataforma devolver a pagina em BASE64 (so leitura, compara textos)."""
import json, glob, os, re
AQUI = os.path.dirname(os.path.abspath(__file__))
BK = sorted(glob.glob(r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\backups_desk\iagenticshmg-*"))[-1]


def page(ch):
    f = glob.glob(os.path.join(BK, "maestros", "%s-*.json" % ch))[0]
    fl = json.loads(json.load(open(f, encoding="utf-8"))["TMaestro"]["Fluxo"])
    return [b["jsonata"] for b in fl["config"] if b["name"] == "PARSE_Page_Html"][0]


raw_ok = {c: page(c) for c in ("8530", "8531", "8534", "8545")}
b64 = {"8532": page("8532"), "8543novo": open(os.path.join(AQUI, "novo", "PARSE_Page_Html.txt"), encoding="utf-8").read()}
old = open(os.path.join(AQUI, "live", "PARSE_Page_Html.txt"), encoding="utf-8").read()
raw_ok["8543antigo"] = old

cands = ["window.print", "@media print", "text/html", "Blob(", "<!DOCTYPE html", "\\u", "&#", "&ldquo;", "!important", "download", "print(", "<svg", "polyline", "preserveAspectRatio", "vector-effect", "\t", "\r", "base64", "data:", "<table", "<iframe", "eval(", "atob(", "%"]
print("%-22s" % "candidato", " ".join("%10s" % k for k in list(raw_ok) + list(b64)))
for c in cands:
    print("%-22s" % repr(c)[:22], " ".join("%10d" % v.count(c) for v in list(raw_ok.values()) + list(b64.values())))
for nome, t in list(raw_ok.items()) + list(b64.items()):
    na = sorted(set(ch for ch in t if ord(ch) > 126))
    print(nome, "nao-ascii:", "".join(na)[:80], "| ctrl:", sorted(set(ord(ch) for ch in t if ord(ch) < 32)))
