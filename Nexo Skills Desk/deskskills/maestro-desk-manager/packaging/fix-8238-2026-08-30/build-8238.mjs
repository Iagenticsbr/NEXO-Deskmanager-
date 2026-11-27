import fs from 'node:fs';
import { auth, getMaestro } from './dm.mjs';
import { encode, decode } from './lzss.mjs';

const rep = (src, from, to, label) => {
  const n = src.split(from).length - 1;
  if (n !== 1) throw new Error(`[${label}] esperava 1 ocorrência, achou ${n}`);
  return src.replace(from, to);
};

const t = await auth();
const mm = await getMaestro(t, '008238');
const fluxo = JSON.parse(mm.TMaestro.Fluxo);
const V0 = mm.TMaestro.Versao;
console.log('lido NEXO v' + V0, '| blocos', fluxo.config.length, '| constants', fluxo.constants.length);

const cfgSig0 = JSON.stringify(fluxo.config.map(b => b.name));
const treeSig0 = fluxo.tree;
const cstSig0 = JSON.stringify(fluxo.constants.map(c => c.key));

// ---------- 1) TEMPLATE (CST_FORM_TEMPLATE_LZSS) ----------
const cst = fluxo.constants.find(c => c.key === 'CST_FORM_TEMPLATE_LZSS');
let html = decode(cst.value);
const html0 = html;

// T1 — collect() passa a incluir itens + anexos (bug: RC "sem itens")
html = rep(html,
  'data.idempotency_key=idempotencyKey;return data}',
  'data.idempotency_key=idempotencyKey;data.itens=collectItens();data.anexos=filesState;return data}',
  'T1 collect');

// T2 — MIA nunca cria unidade nova: casa contra as opções reais (com/sem acento) ou cai em "Outro"
html = rep(html,
  'if(c.unidade){const sel=row.querySelector(".f-un");if([...sel.options].some(o=>o.value===c.unidade))sel.value=c.unidade}',
  'if(c.unidade){const sel=row.querySelector(".f-un");const w=String(c.unidade).trim().toLowerCase();const nd=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase();const op=[...sel.options].find(o=>o.value&&(o.value.toLowerCase()===w||nd(o.value)===nd(w)));sel.value=op?op.value:"Outro"}',
  'T2 applyMiaFields unidade');

// T3 — trata resposta de reprovação da IA + corrige exibição da(s) RC(s) no sucesso
html = rep(html,
  'const d=normalizeResponse(raw);if(!r.ok||!d.ok)throw new Error(d.error||d.mensagem||("HTTP "+r.status));let text;if(d.tipo==="fornecedor"||d.fornecedor_cadastrado){text=d.duplicado?`Fornecedor já cadastrado.\\nCódigo do cliente: ${d.cliente_key}`:`Fornecedor cadastrado com sucesso.\\nCódigo do cliente: ${d.cliente_key}`}else{text=`Solicitação registrada com sucesso.\\nRC: ${d.rc_code}`;if(d.chamado_aberto)text+=`\\nChamado: ${d.chamado_referencia||d.chamado_key}`;if(d.duplicado)text+="\\nA solicitação já havia sido processada; nenhum registro duplicado foi criado."}message("ok",text)}',
  'const d=normalizeResponse(raw);if((!r.ok||!d.ok)&&d.invalido){renderRejeicao(d);return}if(!r.ok||!d.ok)throw new Error(d.error||d.mensagem||("HTTP "+r.status));let text;if(d.tipo==="fornecedor"||d.fornecedor_cadastrado){text=d.duplicado?`Fornecedor já cadastrado.\\nCódigo do cliente: ${d.cliente_key}`:`Fornecedor cadastrado com sucesso.\\nCódigo do cliente: ${d.cliente_key}`}else{const rcs=(d.itens||[]).map(x=>x&&x.rc_code).filter(Boolean);text="Solicitação registrada com sucesso.\\nRC: "+(rcs.join(", ")||d.rc_code||"-");if(d.chamado_aberto)text+="\\nChamado: "+(d.chamado_referencia||d.chamado_key);if(d.duplicado)text+="\\nA solicitação já havia sido processada; nenhum registro duplicado foi criado."}message("ok",text)}',
  'T3 submit result');

// T4 — nova função renderRejeicao() (mostra os motivos na tela do solicitante)
html = rep(html,
  'function collect(){const data=Object.fromEntries(new FormData($("#form")).entries());',
  'function renderRejeicao(d){const m=$("#message");const arr=(Array.isArray(d.motivos)&&d.motivos.length)?d.motivos:[{item:"",motivo:(d.error||"Descrição insuficiente para avaliação.")}];let h=\'<strong>A IA revisou e ainda não liberou esta solicitação.</strong><br>Nada foi criado — ajuste os pontos abaixo e envie novamente.<ul style="margin:8px 0 0;padding-left:20px">\';arr.forEach(x=>{h+=\'<li>\'+(x.item?\'<b>\'+esc(x.item)+\':</b> \':\'\')+esc(x.motivo||\'\');if(Array.isArray(x.perguntas)&&x.perguntas.length)h+=\'<br><span style="opacity:.85">Informe também: \'+x.perguntas.map(esc).join(\' — \')+\'</span>\';h+=\'</li>\'});h+=\'</ul>\';m.className="banner show warn";m.innerHTML=h;m.scrollIntoView({behavior:"smooth",block:"center"})}\nfunction collect(){const data=Object.fromEntries(new FormData($("#form")).entries());',
  'T4 renderRejeicao');

// T5 — guarda client-side: bloqueia envio sem nenhum item preenchido, com mensagem clara
html = rep(html,
  'if(!e.currentTarget.reportValidity())return;const btn=$("#submit"),supplier=selected.id===supplierId;',
  'if(!e.currentTarget.reportValidity())return;const btn=$("#submit"),supplier=selected.id===supplierId;if(!supplier&&!collectItens().some(x=>x.item&&x.item.trim())){message("err","Inclua ao menos um item ou serviço na solicitação.");return}',
  'T5 guard itens');

if (html === html0) throw new Error('template inalterado');

// valida JS do template (troca placeholders __X__ por literais pro node --check)
const jsMatch = html.match(/<script>([\s\S]*)<\/script>/);
if (!jsMatch) throw new Error('bloco <script> não encontrado no template');
let jsForCheck = jsMatch[1]
  .replace(/__MAESTRO_URL_JSON__/g, '"x"')
  .replace(/__CONTEXT_TOKEN_JSON__/g, '"x"')
  .replace(/__CATEGORIES_JSON__/g, '[]');
fs.writeFileSync('tpl-check.js', jsForCheck);

// placeholders de render devem continuar intactos
for (const ph of ['__USER_NAME_HTML__', '__USER_EMAIL_HTML__', '__MAESTRO_URL_JSON__', '__CONTEXT_TOKEN_JSON__', '__CATEGORIES_JSON__']) {
  if (!html.includes(ph)) throw new Error('placeholder perdido: ' + ph);
}

const newB64 = encode(html);
if (decode(newB64) !== html) throw new Error('round-trip LZSS falhou no template novo');
cst.value = newB64;
console.log('template: %d -> %d bytes html | b64 %d -> %d', Buffer.byteLength(html0, 'utf8'), Buffer.byteLength(html, 'utf8'), 16988, newB64.length);

// ---------- 2) PARSE_App (Python) ----------
const app = fluxo.config.find(b => b.name === 'PARSE_App');
let py = app.jsonata;
const py0 = py;

// P1 — helper norm_unidade (lista canônica fixa; ninguém cria unidade nova)
py = rep(py,
  '    def valid_cnpj(value):',
  '    UNIDADES_VALIDAS = ["UN", "Serviço", "Licença", "Mensalidade", "Diária", "Hora", "Kg", "Caixa", "Outro"]\n' +
  '    _UN_MAP = {"un": "UN", "und": "UN", "unid": "UN", "unidade": "UN", "unidades": "UN", "pc": "UN", "pca": "UN", "peca": "UN", "servico": "Serviço", "serviço": "Serviço", "servicos": "Serviço", "serviços": "Serviço", "serv": "Serviço", "licenca": "Licença", "licença": "Licença", "licencas": "Licença", "licenças": "Licença", "lic": "Licença", "mensalidade": "Mensalidade", "mensal": "Mensalidade", "mes": "Mensalidade", "mês": "Mensalidade", "diaria": "Diária", "diária": "Diária", "diarias": "Diária", "dia": "Diária", "hora": "Hora", "horas": "Hora", "hr": "Hora", "h": "Hora", "kg": "Kg", "kgs": "Kg", "quilo": "Kg", "quilos": "Kg", "kilo": "Kg", "kilograma": "Kg", "quilograma": "Kg", "caixa": "Caixa", "caixas": "Caixa", "cx": "Caixa", "outro": "Outro", "outros": "Outro", "outra": "Outro", "na": "Outro", "n/a": "Outro"}\n' +
  '    def norm_unidade(value):\n' +
  '        raw = str(value or "").strip().lower()\n' +
  '        if not raw: return "Outro"\n' +
  '        return _UN_MAP.get(raw, "Outro")\n' +
  '    def valid_cnpj(value):',
  'P1 norm_unidade');

// P2 — process_submit usa norm_unidade
py = rep(py,
  '                un = clean(itp.get("unidade"), 50)',
  '                un = norm_unidade(itp.get("unidade"))',
  'P2 un submit');

// P3 — coleta TODOS os itens reprovados + perguntas pendentes (não para no primeiro)
py = rep(py,
  '            classificacoes = {}\n' +
  '            for p in planned:\n' +
  '                if p["ja_existe"]:\n' +
  '                    continue\n' +
  '                try:\n' +
  '                    ia = classificar_requisicao(p["row"], cfg_alcada, fornecedores_cad)\n' +
  '                except Exception as ie:\n' +
  '                    return {"ok": False, "error": "Não foi possível validar a solicitação agora, tente novamente: " + str(ie)[:200], "correlation_id": corr}\n' +
  '                valido = str(ia.get("requisicao_valida", True)).strip().lower() not in ("false", "nao", "não", "0")\n' +
  '                if not valido:\n' +
  '                    motivo = str(ia.get("motivo_invalidez") or "Descrição insuficiente para avaliação.")\n' +
  '                    return {"ok": False, "invalido": True, "error": "Item \\"" + p["item"] + "\\": " + motivo, "correlation_id": corr}\n' +
  '                classificacoes[p["suf"]] = ia',
  '            classificacoes = {}\n' +
  '            reprovados = []\n' +
  '            for p in planned:\n' +
  '                if p["ja_existe"]:\n' +
  '                    continue\n' +
  '                try:\n' +
  '                    ia = classificar_requisicao(p["row"], cfg_alcada, fornecedores_cad)\n' +
  '                except Exception as ie:\n' +
  '                    return {"ok": False, "error": "Não foi possível validar a solicitação agora, tente novamente: " + str(ie)[:200], "correlation_id": corr}\n' +
  '                valido = str(ia.get("requisicao_valida", True)).strip().lower() not in ("false", "nao", "não", "0")\n' +
  '                if not valido:\n' +
  '                    motivo = str(ia.get("motivo_invalidez") or "Descrição insuficiente para avaliação.").strip()\n' +
  '                    pend = ia.get("perguntas_pendentes") or []\n' +
  '                    if not isinstance(pend, list): pend = [str(pend)]\n' +
  '                    pend = [str(x).strip()[:300] for x in pend if str(x).strip()][:6]\n' +
  '                    reprovados.append({"item": p["item"], "motivo": motivo[:600], "perguntas": pend})\n' +
  '                    continue\n' +
  '                classificacoes[p["suf"]] = ia\n' +
  '            if reprovados:\n' +
  '                resumo = "A solicitação não foi aberta. " + " | ".join(((r["item"] + ": ") if r["item"] else "") + r["motivo"] for r in reprovados)\n' +
  '                return {"ok": False, "invalido": True, "error": resumo[:900], "motivos": reprovados, "correlation_id": corr}',
  'P3 reprovados');

// P4 — mia_chat usa norm_unidade
py = rep(py,
  '            unidades_validas = ("UN", "Servico", "Licenca", "Mensalidade", "Diaria", "Hora", "Kg", "Caixa", "Outro")\n' +
  '            if str(campos.get("unidade", "")) not in unidades_validas:\n' +
  '                campos["unidade"] = "Outro"',
  '            campos["unidade"] = norm_unidade(campos.get("unidade"))',
  'P4 mia unidade');

// P5 — prompt da MIA proíbe criar unidade/categoria nova
py = rep(py,
  '"Falta dado: 1 pergunta objetiva, nunca invente. Completo: pare e devolva JSON.',
  '"Falta dado: 1 pergunta objetiva, nunca invente. NUNCA crie categorias, unidades de medida ou valores novos: use somente os ids de categoria e as unidades exatas listadas; unidade fora da lista => \\"Outro\\". Completo: pare e devolva JSON.',
  'P5 mia prompt');

if (py === py0) throw new Error('PARSE_App inalterado');
app.jsonata = py;
fs.writeFileSync('parse_app.new.py', py);
fs.writeFileSync('form-template.new.html', html);

// ---------- sanity ----------
const checks = {
  'blocos iguais': JSON.stringify(fluxo.config.map(b => b.name)) === cfgSig0,
  'tree igual': fluxo.tree === treeSig0,
  'constants iguais': JSON.stringify(fluxo.constants.map(c => c.key)) === cstSig0,
  'PARSE_App tem #python,response!': py.startsWith('#python,response!'),
  'PARSE_App termina com response =': /response = portal_rc_app\(memoria\)\s*$/.test(py.trim()),
};
console.log(checks);
if (Object.values(checks).some(v => !v)) throw new Error('sanity falhou');

const newFluxoJson = JSON.stringify(fluxo);
fs.writeFileSync('fluxo-8238.new.json', newFluxoJson);
console.log('novo Fluxo JSON chars:', newFluxoJson.length, '(antes:', mm.TMaestro.Fluxo.length, ')');
console.log('OK -> fluxo-8238.new.json / parse_app.new.py / form-template.new.html / tpl-check.js');
console.log('BASE_VERSION', V0);
