import { auth, getMaestro } from './dm.mjs';
import { decode } from './lzss.mjs';
const t = await auth();
const mm = await getMaestro(t, '008238');
const f = JSON.parse(mm.TMaestro.Fluxo);
console.log('LIVE agora v'+mm.TMaestro.Versao, '| blocos', f.config.length, '| constants', f.constants.length);
const html = decode(f.constants.find(c=>c.key==='CST_FORM_TEMPLATE_LZSS').value);
const py = f.config.find(b=>b.name==='PARSE_App').jsonata;
const chk = {
  'T1 collect itens':  html.includes('data.itens=collectItens();data.anexos=filesState;return data}'),
  'T4 renderRejeicao': html.includes('function renderRejeicao('),
  'T5 guard':          html.includes('!collectItens().some(x=>x.item&&x.item.trim())'),
  'T2 mia unidade':    html.includes('nd(o.value)===nd(w)'),
  'T3 submit result':  html.includes('&&d.invalido){renderRejeicao(d);return}'),
  'P1 norm_unidade':   py.includes('def norm_unidade(value):'),
  'P3 reprovados':     py.includes('reprovados.append({'),
  'P5 mia prompt':     py.includes('NUNCA crie categorias, unidades de medida'),
  'py marker':         py.startsWith('#python,response!'),
  'template placeholders': ['__MAESTRO_URL_JSON__','__CONTEXT_TOKEN_JSON__','__CATEGORIES_JSON__'].every(p=>html.includes(p)),
};
console.log(chk);
console.log('tudo OK?', Object.values(chk).every(Boolean));
