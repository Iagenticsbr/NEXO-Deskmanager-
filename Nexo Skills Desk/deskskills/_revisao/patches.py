import re
LOGO = ('<span class="nxlogo" style="display:inline-flex;align-items:center;gap:8px;vertical-align:middle">'
        '<svg viewBox="0 0 330 243" width="{w}" height="{h}" role="img" aria-label="Nexo"><defs><linearGradient id="nxg{n}" gradientUnits="userSpaceOnUse" x1="14" y1="0" x2="316" y2="0">'
        '<stop offset="0" stop-color="#6B9EF8"/><stop offset=".38" stop-color="#6C66F3"/><stop offset=".72" stop-color="#7607E8"/><stop offset="1" stop-color="#3B1478"/></linearGradient></defs>'
        '<g fill="none" stroke="url(#nxg{n})" stroke-width="14"><circle cx="45" cy="121" r="24"/><circle cx="45" cy="201" r="24"/><circle cx="125" cy="41" r="24"/><circle cx="125" cy="121" r="24"/>'
        '<circle cx="125" cy="201" r="24"/><circle cx="205" cy="121" r="24"/><circle cx="285" cy="201" r="24"/><path d="M45 145v32M125 65v32M142 184l46-46M222 138l46 46"/></g></svg>'
        '<span style="font-weight:800;letter-spacing:-.02em;font-size:{fs}px;color:#131723;font-family:inherit">Nexo</span></span>')

def logo(w=30, h=22, fs=16, n=1):
    return LOGO.format(w=w, h=h, fs=fs, n=n)

RX_LOGO = re.compile(r'<span style="[^"]*">\s*<img src="https://d26ms337shgvg4[^"]*"[^>]*>\s*</span>')

def troca_logo(html, **kw):
    novo, n = RX_LOGO.subn(lambda m: logo(**kw), html)
    assert n >= 1, "logo cloudfront nao encontrado"
    return novo

SHIM = ("<script>(function(){try{window.localStorage.getItem('__ls_probe__');}catch(e){var _m={};Object.defineProperty(window,'localStorage',{configurable:true,value:{"
        "getItem:function(k){return Object.prototype.hasOwnProperty.call(_m,k)?_m[k]:null;},setItem:function(k,v){_m[k]=String(v);},removeItem:function(k){delete _m[k];},"
        "clear:function(){_m={};},key:function(i){return Object.keys(_m)[i]||null;},get length(){return Object.keys(_m).length;}}});}"
        "try{window.sessionStorage.getItem('__ss_probe__');}catch(e2){var _s={};Object.defineProperty(window,'sessionStorage',{configurable:true,value:{"
        "getItem:function(k){return Object.prototype.hasOwnProperty.call(_s,k)?_s[k]:null;},setItem:function(k,v){_s[k]=String(v);},removeItem:function(k){delete _s[k];},clear:function(){_s={};}}});}})();</script>")

def add_shim(html):
    if "__ls_probe__" in html:
        return html
    assert html.count("<head>") >= 1
    return html.replace("<head>", "<head>" + SHIM, 1)

OLD_API = "async function api(url,payload){var r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});var t=await r.text();try{return JSON.parse(t)}catch(e){return {ok:'N',erro:'Resposta inesperada do servidor',raw:t.slice(0,180)}}}"
NEW_API = ("async function api(url,payload){try{var ctl=new AbortController();var tm=setTimeout(function(){ctl.abort()},90000);"
           "var r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:ctl.signal});clearTimeout(tm);var t=await r.text();"
           "try{return JSON.parse(t)}catch(e){return {ok:'N',erro:'Resposta inesperada do servidor',raw:t.slice(0,180)}}}"
           "catch(e){return {ok:'N',erro:'Sem conexão com o servidor ('+(e&&e.name==='AbortError'?'tempo esgotado':(e&&e.message)||e)+'). Clique em Atualizar.'}}}")

def patch_8195(html):
    assert html.count(OLD_API) == 1, "api() do 8195 nao bate: %d" % html.count(OLD_API)
    html = html.replace(OLD_API, NEW_API)
    html = add_shim(html)
    html = troca_logo(html, w=30, h=22, fs=16, n=95)
    return html
