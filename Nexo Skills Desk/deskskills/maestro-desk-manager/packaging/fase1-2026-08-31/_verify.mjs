import fs from 'node:fs';
import { auth, getMaestro } from './dm.mjs';
const NEW = fs.readFileSync('parse_app.new.py','utf8').replace(/\r\n/g,'\n');
const t = await auth();
const mm = await getMaestro(t,'008238');
const f = JSON.parse(mm.TMaestro.Fluxo);
const app = f.config.find(b=>b.name==='PARSE_App');
console.log('LIVE v'+mm.TMaestro.Versao,'| blocos',f.config.length,'| constants',f.constants.length);
console.log('PARSE_App bate byte-a-byte com parse_app.new.py:', app.jsonata.replace(/\r\n/g,'\n') === NEW);
console.log('tree intacto:', f.tree.length, 'chars |', (f.tree.match(/;/g)||[]).length, 'refs');
console.log('constants:', f.constants.map(c=>c.key).join(', ').slice(0,200));
const chk = {
  'sem montar_regras_alcada': !JSON.stringify(f).includes('montar_regras_alcada'),
  'sem classificar_requisicao': !JSON.stringify(f).includes('classificar_requisicao'),
  'tem calcular_alcada': app.jsonata.includes('def calcular_alcada'),
  'tem validar_requisicao': app.jsonata.includes('def validar_requisicao'),
  'gate novo': app.jsonata.includes('1 chamada de IA valida a RC inteira'),
};
console.log(chk);
