import fs from 'node:fs';
import { auth, getMaestro } from './dm.mjs';
const t = await auth();
const mm = await getMaestro(t, '008238');
const stamp = new Date().toISOString().replace(/[:.]/g,'-');
const dir = '../backups/'+stamp+'-PRE-FIX-RC';
fs.mkdirSync(dir,{recursive:true});
fs.writeFileSync(dir+'/8238-NEXO_Master.json', JSON.stringify(mm,null,1));
console.log('backup v'+mm.TMaestro.Versao+' -> '+dir);
