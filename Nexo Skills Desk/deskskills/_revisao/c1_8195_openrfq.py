"""IAG-47: 8195 passa a abrir uma RFQ especifica quando a casca pede (comando /rfq):
 - postMessage {nx:'open-rfq', rfq:'RFQ-..'} vindo da casca
 - NX_VIEW === 'rfq:<cod>' no carregamento
Patch cirurgico no bloco PARSE_Page_Html (so acrescenta um <script> antes de </body>)."""
import sys, json
import dm_deploy as dd

APPLY = "--apply" in sys.argv
CHAVE = "8195"
BLOCO = "PARSE_Page_Html"

SNIP = ("<script>(function(){function _abrir(c){if(!c)return;try{if(typeof abrirDossie==='function')abrirDossie(c)}catch(e){}}"
        "window.addEventListener('message',function(e){var d=e.data||{};if(d&&d.nx==='open-rfq'&&d.rfq)_abrir(d.rfq)});"
        "try{var v=window.NX_VIEW||'';if(v.indexOf('rfq:')===0){var cod=v.slice(4);var t=0;var iv=setInterval(function(){t++;"
        "if(typeof abrirDossie==='function'){clearInterval(iv);_abrir(cod)}else if(t>20){clearInterval(iv)}},400)}}catch(e){}})();</script>")

d, fluxo, tok = dd.pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
html = by[BLOCO]["jsonata"]
assert "nx==='open-rfq'" not in html, "ja aplicado?"
assert html.count("</body>") == 1, "ancora </body> nao unica"
new = html.replace("</body>", SNIP + "</body>", 1)
assert new != html
by[BLOCO]["jsonata"] = new
dd.node_check(new, "8195_openrfq")
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == [BLOCO], difs
print("OK %s %d -> %d bytes; so %s mudou" % (CHAVE, len(html), len(new), BLOCO))
if not APPLY:
    print("DRY-RUN")
    sys.exit(0)
bk = dd.backup(CHAVE, d, "IAG-47-8195-OPENRFQ")
n = dd.put(CHAVE, fluxo, tok)
d2, f2, _ = dd.pull(CHAVE, tok)
assert "nx==='open-rfq'" in {b["name"]: b for b in f2["config"]}[BLOCO]["jsonata"]
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
