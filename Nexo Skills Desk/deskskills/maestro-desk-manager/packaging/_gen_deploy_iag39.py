"""Gera o script de deploy do IAG-39 para rodar NO CONSOLE DO NAVEGADOR logado na
plataforma Desk Manager (caminho same-origin, sem o limite HTTP 413 da API externa).

O script:
  1. le o Fluxo vivo do 8238 (POST /Maestro same-origin);
  2. substitui SOMENTE a constante CST_FORM_TEMPLATE_LZSS pelo template novo
     (ja comprimido em LZSS aqui, e reverificado no browser por decode());
  3. confirma que blocos, tree, constants e PARSE_App ficaram IDENTICOS;
  4. confirma que os 9 placeholders continuam presentes;
  5. envia via PUT /Maestro (Menu=FluxoMConstrutor) same-origin;
  6. retorna status e tamanhos.

Nao envia nada a partir do Python — so gera o arquivo deploy-iag39-browser.js.
"""
import json
from _lzss import compress, decode_template

# template novo do IAG-39 (fonte da verdade editada)
novo_html = open("_form_template.html", encoding="utf-8").read()

# comprime e valida round-trip localmente antes de embutir
nb = compress(novo_html)
assert decode_template(nb) == novo_html, "round-trip LZSS do template novo falhou"

# confirma placeholders no template novo
PH = ["__USER_NAME_HTML__","__USER_EMAIL_HTML__","__MAESTRO_URL_JSON__",
      "__CONTEXT_TOKEN_JSON__","__CATEGORIES_JSON__","__USER_NAME_ATTR__",
      "__USER_EMAIL_ATTR__","__CLIENT_NAME_ATTR__","__USER_COSTCENTER_ATTR__"]
for ph in PH:
    assert ph in novo_html, "placeholder ausente no template novo: %s" % ph

# decoder LZSS browser-safe (identico ao precedente validado em fix-8238-2026-08-30)
LZSS_DECODE = r"""
function decode(b64){
  const bin=atob(b64); const data=new Uint8Array(bin.length);
  for(let k=0;k<bin.length;k++) data[k]=bin.charCodeAt(k);
  const out=[]; let i=0;
  while(i<data.length){
    const flags=data[i]; i++;
    for(let bit=0;bit<8;bit++){
      if(i>=data.length) break;
      if(flags&(1<<bit)){
        const a=data[i],b=data[i+1]; i+=2;
        const distance=((a<<4)|(b>>4))+1; const length=(b&15)+3;
        for(let k=0;k<length;k++) out.push(out[out.length-distance]);
      } else { out.push(data[i]); i++; }
    }
  }
  return new TextDecoder('utf-8').decode(new Uint8Array(out));
}
""".strip()

# o b64 do template novo, embutido como string JS
NB_JS = json.dumps(nb)
PH_JS = json.dumps(PH)

script = """(async () => {
  // ==== IAG-39: deploy do novo template de formulario no Maestro 8238 ====
  // Caminho same-origin (sem limite 413 da API externa). Idempotente-safe:
  // se algo divergir, lanca erro ANTES do PUT e nada e' alterado.
%s
  const NOVO_B64 = %s;   // template novo (LZSS), gerado e round-trip-validado offline
  const PH = %s;
  const H={'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8','X-Requested-With':'XMLHttpRequest'};

  // 1) ler o Fluxo vivo
  const g=await fetch('/Maestro',{method:'POST',credentials:'same-origin',headers:H,body:'Dados='+encodeURIComponent(JSON.stringify({Chave:'008238'}))+'&Origem=Construtor&App=Ticket'});
  const gj=await g.json();
  const V0=gj.TMaestro.Versao;
  const fluxo=JSON.parse(gj.TMaestro.Fluxo);
  const sig0=JSON.stringify(fluxo.config.map(b=>b.name));
  const tree0=fluxo.tree;
  const cst0=JSON.stringify(fluxo.constants.map(c=>c.key));
  const parseApp0=(fluxo.config.find(b=>b.name==='PARSE_App')||{}).jsonata;

  // 2) validar que o template novo descomprime e tem todos os placeholders
  const htmlNovo=decode(NOVO_B64);
  for(const ph of PH){ if(!htmlNovo.includes(ph)) throw new Error('placeholder perdido no template novo: '+ph); }

  // 3) substituir SOMENTE a constante do template
  const cst=fluxo.constants.find(c=>c.key==='CST_FORM_TEMPLATE_LZSS');
  if(!cst) throw new Error('CST_FORM_TEMPLATE_LZSS nao encontrada');
  const b64Vivo=cst.value;
  if(b64Vivo===NOVO_B64) throw new Error('template ja esta na versao IAG-39 (nada a fazer)');
  cst.value=NOVO_B64;

  // 4) travas de seguranca: nada mais pode ter mudado
  if(JSON.stringify(fluxo.config.map(b=>b.name))!==sig0) throw new Error('blocos mudaram');
  if(fluxo.tree!==tree0) throw new Error('tree mudou');
  if(JSON.stringify(fluxo.constants.map(c=>c.key))!==cst0) throw new Error('constants mudaram');
  if((fluxo.config.find(b=>b.name==='PARSE_App')||{}).jsonata!==parseApp0) throw new Error('PARSE_App mudou (nao deveria)');

  // 5) enviar via FluxoMConstrutor (same-origin, sem limite 413)
  const fjson=JSON.stringify(fluxo);
  const fb64=btoa(encodeURIComponent(fjson));
  const dados=JSON.stringify({TMaestro:{Chave:'008238',Fluxo:fb64,Panel:'FluxoMConstrutor'}});
  const pr=await fetch('/Maestro',{method:'PUT',credentials:'same-origin',headers:H,body:'Dados='+encodeURIComponent(dados)+'&Menu=FluxoMConstrutor&App=Ticket'});
  const ptxt=await pr.text();
  return ({tag:'IAG-39', baseVersion:V0, putStatus:pr.status, resp:ptxt.slice(0,300), fluxoChars:fjson.length, tplB64Vivo:b64Vivo.length, tplB64Novo:NOVO_B64.length});
})()""" % (LZSS_DECODE, NB_JS, PH_JS)

open("deploy-iag39-browser.js", "w", encoding="utf-8").write(script)
print("gerado deploy-iag39-browser.js:", len(script), "chars")
print("template novo b64 const:", len(nb))
