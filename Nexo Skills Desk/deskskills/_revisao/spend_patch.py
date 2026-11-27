import re

PARSE_PEDIDOS = '''#python,resultado!
def logica(memoria):
 import requests, json as _j
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "pedidos_json": "[]"}
 try:
  ocs = (requests.post("https://api.desk.ms/TablesMaestro11/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40).json() or {}).get("root") or []
  rfqs = (requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40).json() or {}).get("root") or []
  cat_por_rfq = dict((str(q.get("Campo27", "")), str(q.get("Campo38", "") or "")) for q in rfqs)
  pedidos = []
  for o in ocs:
   try:
    v = float(str(o.get("Campo41") or "0").replace(",", "."))
   except Exception:
    v = 0.0
   d = str(o.get("Campo37") or "")[:10]
   dbr = (d[8:10] + "/" + d[5:7] + "/" + d[0:4]) if len(d) == 10 else ""
   pedidos.append({"pedido": o.get("Campo26", ""), "data": dbr, "categoria": cat_por_rfq.get(str(o.get("Campo27", "")), "") or "Nao classificado",
    "fornecedor": o.get("Campo31", "") or "Nao informado", "valor": v})
  out["pedidos_json"] = _j.dumps(pedidos, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

def add_case(fluxo):
    base = "BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao.PARSE_Tipo_da_acao.HTTP_Registros_RC"
    names = [b["name"] for b in fluxo["config"]]
    if "CASE_ListarPedidos" in names:
        next(b for b in fluxo["config"] if b["name"] == "PARSE_ListarPedidos")["jsonata"] = PARSE_PEDIDOS
        return fluxo
    fluxo["config"].append({"name": "CASE_ListarPedidos", "statement": '{{BEGIN_init.acao}}="ListarPedidos"'})
    fluxo["config"].append({"name": "PARSE_ListarPedidos", "response_model": {"ok": "", "erro": "", "pedidos_json": ""}, "jsonata": PARSE_PEDIDOS})
    fluxo["tree"] += ";" + base + ".CASE_ListarPedidos;" + base + ".CASE_ListarPedidos.PARSE_ListarPedidos"
    return fluxo

NOVA_FN = '''var URL_SPEND='__URL__';
async function carregarPedidos(){
  var erro='';
  try{
    var resp=await fetch(URL_SPEND,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({acao:'ListarPedidos'})});
    var data=await resp.json();
    if(data.ok!=='S') throw new Error(data.erro||'Falha ao consultar os pedidos.');
    PEDIDOS=JSON.parse(data.pedidos_json||'[]').map(normalizarPedido);
  }catch(e){ PEDIDOS=[]; erro=String((e&&e.message)||e); }
  var av=document.getElementById('aviso');
  if(erro) av.innerHTML='<div class="aviso-demo"><b>Não foi possível carregar os pedidos.</b> '+esc(erro)+' Recarregue a tela em instantes.</div>';
  else if(!PEDIDOS.length) av.innerHTML='<div class="aviso-demo"><b>Ainda não há pedidos de compra.</b> Os valores aparecem aqui assim que as ordens de compra (OC) forem geradas.</div>';
  else av.innerHTML='';
  popularFiltros();
  renderKpis();
  renderPedidos();
}'''

def patch_page(html, url):
    rx = re.compile(r"async function carregarPedidos\(\)\{.*?renderPedidos\(\);\n\}", re.S)
    assert len(rx.findall(html)) == 1
    html = rx.sub(lambda m: NOVA_FN.replace("__URL__", url), html, count=1)
    assert "PedidosCompra" in html
    html = html.replace("PedidosCompra", "OC_Compras")
    # dados de exemplo nao devem mais existir na tela
    rx2 = re.compile(r"// Dados de demonstra[^\n]*\nvar DEMO=\[.*?\];\n", re.S)
    html, n = rx2.subn("", html, count=1)
    assert n == 1, "DEMO"
    return html
