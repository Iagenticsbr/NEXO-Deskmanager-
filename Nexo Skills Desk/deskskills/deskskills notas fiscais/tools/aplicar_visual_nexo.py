# -*- coding: utf-8 -*-
"""Aplica a identidade do Nexo Compras e a tela inicial MIA em embeds/pagina.html (uma vez; guarda copia .bak)."""
import os, re, shutil, sys
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "embeds")
P = os.path.join(R, "pagina.html")
t = open(P, encoding="utf-8").read()
if "miaView" in t:
    sys.exit("ja aplicado")
shutil.copy(P, P + ".bak")
casca = open(os.path.join(R, "_casca.html"), encoding="utf-8").read()
mia = open(os.path.join(R, "_mia_cert.html"), encoding="utf-8").read()


def troca(velho, novo, n=1):
    global t
    assert t.count(velho) == n, ("nao achei (ou achei %d): " % t.count(velho)) + velho[:80]
    t = t.replace(velho, novo)


# 1) casca
t = casca + t[t.index("<script>"):]
# 2) endpoints e roteamento
troca('var EP={api:"__URL_API__",dec:"__URL_DECISOES__",rec:"__URL_RECEBIMENTO__",mot:"__URL_MOTOR__"};',
      'var EP={api:"__URL_API__",dec:"__URL_DECISOES__",rec:"__URL_RECEBIMENTO__",mot:"__URL_MOTOR__",cert:"__URL_CERT__"};')
ini = t.index("var TELAS=")
fim = t.index("function atualizaSessao()")
t = t[:ini] + r'''var IC={mia:'<path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.9z"/>',visao:'<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/>',recs:'<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/>',
 forns:'<path d="M3 21h18M5 21V7l7-4 7 4v14"/><path d="M9 9h1M14 9h1M9 13h1M14 13h1M9 17h6"/>',notas:'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
 revisao:'<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',config:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>'};
var TELAS=[["Assistente",[["mia","MIA"]]],["Análise de gasto",[["visao","Visão geral"],["recs","Recomendações"],["forns","Fornecedores"]]],["Notas fiscais",[["notas","Banco de notas"],["revisao","Revisão"]]],["Administração",[["config","Configurações"]]]];
function menu(){var c=S.sessao.contadores;var m="";TELAS.forEach(function(g){var it="";g[1].forEach(function(t){if(t[0]==="config"&&!pode("config"))return;if(t[0]==="revisao"&&!pode("revisar"))return;
  var b=t[0]==="revisao"&&c.revisao?'<span class="badge">'+c.revisao+'</span>':(t[0]==="notas"&&c.problema?'<span class="badge cinza" title="com problema">'+c.problema+'</span>':"");
  it+='<button class="ni'+(t[0]==="mia"?" mia":"")+(S.tela===t[0]?" on":"")+'" '+(S.tela===t[0]?'aria-current="page" ':"")+'onclick="ir(\''+t[0]+'\')"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+IC[t[0]]+'</svg><span class="lbl">'+t[1]+'</span>'+b+'</button>'});
  if(it)m+='<div class="ns">'+g[0]+'</div>'+it});
 document.getElementById("menu").innerHTML=m;document.getElementById("btEnviar").style.display=pode("enviar")?"":"none"}
function ir(t,extra){S.tela=t;S.extra=extra||{};document.getElementById("lay").classList.remove("open");menu();
 var eMia=t==="mia";document.getElementById("miaView").style.display=eMia?"":"none";document.getElementById("pgView").style.display=eMia?"none":"";document.getElementById("main").scrollTop=0;
 if(eMia){telaMia();return}
 var tit={visao:"Visão geral",recs:"Recomendações de sourcing",notas:"Banco de notas",forns:"Fornecedores",revisao:"Revisão",config:"Configurações",onb:"Configure o Nexo Spend NF"}[t]||"";
 document.getElementById("titulo").textContent=tit;esqueleto();
 ({visao:telaVisao,recs:telaRecs,notas:telaNotas,forns:telaForns,revisao:telaRevisao,config:telaConfig,onb:telaOnb}[t])()}
''' + t[fim:]
# 3) MIA + certificado antes das configuracoes
troca("<script>\nfunction telaConfig(){", mia + "\n<script>\nfunction telaConfig(){")
# 4) aba Certificado e SEFAZ
troca('var abas=[["empresas","Empresas"],["entradas","Entradas de nota"],', 'var abas=[["empresas","Empresas"],["entradas","Entradas de nota"],["certificado","Certificado e SEFAZ"],')
troca(' if(aba==="usuarios")return telaUsuarios(abas,aba);', ' if(aba==="usuarios")return telaUsuarios(abas,aba);\n if(aba==="certificado")return telaCert(abas,aba);')
troca(" var corpo=\"\";", " var corpo=\"\";if(aba===\"certificado\"){telaCert(abas,aba);return}")
troca('<b>Busca automática das notas emitidas contra o CNPJ (SEFAZ / NFS-e nacional)</b><p class="mut peq">Pendente: exige autorizar o certificado digital da empresa e registrar a ciência da operação. Fica para a fase de automação; o onboarding segue com e-mail, ERP e upload.</p>',
      '<div class="lin esp"><b>Busca automática das notas emitidas contra o CNPJ (SEFAZ e NFS-e nacional)</b><span class="chip">'+"'+(en.busca_nfe||en.busca_nfse?\"configurada\":\"desligada\")+'"+'</span></div><p class="peq">Usa o certificado digital A1 da empresa. <a onclick="S.extra={aba:\\\'certificado\\\'};telaConfig()">Abrir Certificado e SEFAZ</a></p>')
troca('<div class="card" style="margin-top:8px"><b>Busca automática por CNPJ</b><div class="peq mut">Pendente (exige certificado digital) — os demais passos seguem.</div></div>',
      '<div class="card" style="margin-top:8px"><b>Busca automática por CNPJ</b><div class="peq mut">Envie o certificado A1 em Configurações › Certificado e SEFAZ.</div></div>')
# 5) so dados reais: sem marcar como demonstracao
troca("""(pode("config")?'<label><input type="checkbox" id="demo" style="width:auto"> Marcar como demonstração</label>':"")""", '""')
troca("""'<div class="card" style="margin-top:12px"><b>Dados de demonstração</b><p class="peq">Apaga as notas enviadas como “demonstração”, os arquivos, fornecedores e recomendações que dependem só delas.</p><button onclick="if(confirm(\\'Apagar todos os dados de demonstração?\\'))A(\\'demo_limpar\\').then(function(r){toast(r.mensagem);api(\\'mot\\',\\'recalcular\\',{forcar:\\'S\\'});atualizaSessao()}).catch(function(e){toast(e.message)})">Apagar dados de demonstração</button></div>'+""", "")
# 6) inicio: abre na MIA, avatar e papel
troca("""atualizaSessao().then(function(s){document.getElementById("usuario").textContent=s.usuario.nome;S.periodo={meses:s.preferencias.periodo_meses||12};""",
      """atualizaSessao().then(function(s){document.getElementById("usuario").textContent=s.usuario.nome;var ini=(s.usuario.nome||"?").split(" ").filter(Boolean);document.getElementById("avatar").textContent=((ini[0]||"?")[0]+(ini.length>1?ini[ini.length-1][0]:"")).toUpperCase();
  document.getElementById("papel").textContent=s.usuario.perfis.map(function(p){return PERF[p]||p}).slice(0,2).join(" · ");S.periodo={meses:s.preferencias.periodo_meses||12};""")
troca("""  if(s.pode.config&&!s.onboarding.concluido&&!s.contadores.notas)ir("onb");else ir("visao")}""", """  ir("mia")}""")
troca("Abra o NexoSpend NF pelo menu do Painel do Desk Manager.", "Abra o Nexo Spend NF pela aba do Space ou pelo menu do Painel do Desk Manager.")
troca("Peça ao administrador para liberar seu perfil no NexoSpend NF.", "Peça ao administrador para liberar seu perfil no Nexo Spend NF.")
t = t.replace("Isso ajuda o NexoSpend a recomendar melhor.", "Isso ajuda a MIA a recomendar melhor.").replace("O NexoSpend aprendeu com", "A MIA aprendeu com")
t = t.replace('style="display:inline-block;padding:8px 14px;border-radius:8px;background:var(--roxo);color:#fff;cursor:pointer"', 'style="display:inline-block;padding:9px 16px;border-radius:12px;background:var(--vibrante);color:#fff;cursor:pointer;font-weight:600"')
t = t.replace('style="margin-top:14px" class="card" style="padding:0"', 'class="card" style="margin-top:14px;padding:0"')
t = t.replace("color:#92400e", "color:var(--alerta)").replace("border-color:#fecaca", "border-color:#F5C2BD")
open(P, "w", encoding="utf-8").write(t)
print("ok", len(t))
