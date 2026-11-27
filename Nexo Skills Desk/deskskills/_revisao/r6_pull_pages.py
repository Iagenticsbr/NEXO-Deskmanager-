"""Leitura (somente pull): salva o HTML vivo do 8195 e do 8704 e localiza o historico de RFQs fechadas."""
import sys, re, json
import dm_deploy as dd
for ch in ("8195", "8704"):
    d, f, t = dd.pull(ch)
    by = {b["name"]: b for b in f["config"]}
    h = by["PARSE_Page_Html"]["jsonata"]
    open("live/%s_page_0810.html" % ch, "w", encoding="utf-8").write(h)
    print(ch, len(h), [b["name"] for b in f["config"] if b["name"].startswith("PARSE_")][:60])
h = open("live/8195_page_0810.html", encoding="utf-8").read()
for m in re.finditer(r"(?i)hist[oó]rico de RFQs|hist_busca|id=\"h_|rfq_hist|function [A-Za-z_]*[hH]ist[A-Za-z_]*\(", h):
    print(m.start(), repr(h[max(0, m.start() - 80):m.start() + 160]))
