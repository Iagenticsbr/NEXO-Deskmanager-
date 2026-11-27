import re, json
import patches

def torre_html(webhook):
    html = '''<!DOCTYPE htm>
<html lang="pt-BR">
<head>
''' + patches.SHIM + '''
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Torre de Controle · Nexo</title>
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--escuro:#060E28;--vibrante:#0237FF;--claro:#A9DBFF;--cinza:#EEF2FB;--mut:#4A5565;--faint:#8B96A8;--line:rgba(6,14,40,.10);--ok:#009B3A;--warn:#B9770E;--err:#D92D20;--font:'Hanken Grotesk',system-ui,sans-serif}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:var(--font);background:var(--cinza);color:var(--escuro);font-size:14px;line-height:1.5}
.top{background:#fff;border-bottom:1px solid var(--line);padding:14px 24px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.top b{font-size:15.5px;font-weight:700;margin-right:auto}
.top small{color:var(--faint);font-size:11.5px}
.btn{background:#fff;color:var(--vibrante);border:1px solid var(--claro);border-radius:10px;padding:7px 14px;font-size:12.5px;font-weight:600;cursor:pointer;font-family:inherit}
.wrap{max-width:1180px;margin:22px auto;padding:0 20px}
.kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:18px}
.k{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px 18px}
.k span{display:block;font-size:12px;color:var(--mut);font-weight:600}
.k b{display:block;font-size:30px;font-weight:800;letter-spacing:-.02em;margin-top:2px}
.k.alerta b{color:var(--err)}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-bottom:18px}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 20px}
h2{font-size:14.5px;font-weight:700;margin-bottom:12px}
.row{display:flex;align-items:center;gap:10px;margin:8px 0;font-size:13px}
.row .n{flex:0 0 150px;color:var(--mut);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.row .bar{flex:1;height:8px;background:var(--cinza);border-radius:99px;overflow:hidden}
.row .bar i{display:block;height:100%;background:var(--vibrante);border-radius:99px}
.row .v{flex:0 0 32px;text-align:right;font-weight:700}
.empty{color:var(--faint);font-size:13px;padding:18px;text-align:center;background:var(--cinza);border-radius:10px}
.tw{overflow-x:auto}
table{width:100%;border-collapse:collapse;min-width:520px}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid rgba(6,14,40,.06);font-size:13px}
th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--faint);background:var(--cinza)}
.tag{display:inline-block;padding:2px 10px;border-radius:99px;font-size:11.5px;font-weight:600;background:#FDEBEC;color:var(--err)}
@media(max-width:720px){.top{padding:10px 14px}.wrap{padding:0 12px;margin:14px auto}.row .n{flex-basis:110px}}
</style>
</head>
<body>
<div class="top">''' + patches.logo(w=28, h=20, fs=15, n=70) + '''<b>Torre de Controle</b><small id="ts"></small><button class="btn" type="button" onclick="carregar()">Atualizar</button></div>
<div class="wrap">
<div class="kp" id="kp"><div class="empty" style="grid-column:1/-1">Carregando…</div></div>
<div class="cols" id="cols"></div>
<div class="card"><h2>Casos críticos</h2><div class="tw"><table><thead><tr><th>Tipo</th><th>Código</th><th>Detalhe</th></tr></thead><tbody id="tb"></tbody></table></div></div>
</div>
<script>
var URL_T="''' + webhook + '''";
function esc(s){var d=document.createElement('div');d.textContent=(s==null?'':s);return d.innerHTML}
function barras(t,o){var ks=Object.keys((o&&o.por_status)||{});var mx=1;ks.forEach(function(k){mx=Math.max(mx,o.por_status[k])});
return '<div class="card"><h2>'+t+' <span style="color:var(--faint);font-weight:500">· '+((o&&o.total)||0)+'</span></h2>'+(ks.length?ks.sort(function(a,b){return o.por_status[b]-o.por_status[a]}).map(function(k){var v=o.por_status[k];return '<div class="row"><span class="n" title="'+esc(k)+'">'+esc(k)+'</span><span class="bar"><i style="width:'+Math.round(v/mx*100)+'%"></i></span><span class="v">'+v+'</span></div>'}).join(''):'<div class="empty">Sem registros.</div>')+'</div>'}
async function carregar(){
try{var r=await fetch(URL_T,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'Resumo'})});var d=await r.json();
if(d.ok!=='S')throw new Error(d.erro||'Falha');
var cr=d.criticos||[];
document.getElementById('kp').innerHTML=[['RCs',d.rc.total],['Cotações (RFQ)',d.rfq.total],['Ordens de compra',d.oc.total],['Casos críticos',cr.length]].map(function(x,i){return '<div class="k'+(i===3&&x[1]>0?' alerta':'')+'"><span>'+x[0]+'</span><b>'+x[1]+'</b></div>'}).join('');
document.getElementById('cols').innerHTML=barras('RCs por status',d.rc)+barras('Cotações por status',d.rfq)+barras('Ordens de compra por status',d.oc);
document.getElementById('tb').innerHTML=cr.length?cr.map(function(c){return '<tr><td><span class="tag">'+esc(c.tipo)+'</span></td><td>'+esc(c.chave)+'</td><td>'+esc(c.detalhe)+'</td></tr>'}).join(''):'<tr><td colspan="3"><div class="empty">Nenhum caso crítico. Tudo em dia.</div></td></tr>';
var ag=new Date();document.getElementById('ts').textContent='Atualizado às '+ag.toTimeString().slice(0,8);
}catch(e){document.getElementById('kp').innerHTML='<div class="empty" style="grid-column:1/-1">Não foi possível carregar a Torre de Controle. '+esc(e.message||'')+'</div>'}}
carregar();
</script>
</body>
</html>'''
    assert "{{" not in html
    return html

def patch_torre(old):
    wh = re.search(r'fetch\("(https://[^"]+8704\.[^"]+)"', old) or re.search(r'URL_T="(https://[^"]+)"', old)
    return torre_html(wh.group(1))

def patch_resumo(code):
    assert code.count("rfqs = _rows(H, 3)") == 1
    return code.replace("rfqs = _rows(H, 3)", "rfqs = _rows(H, 26)")
