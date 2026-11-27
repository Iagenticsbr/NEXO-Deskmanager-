import { auth, getMaestro } from './dm.mjs';
const t = await auth();
const mm = await getMaestro(t,'008238');
const tg = mm.TMaestro.TokenGet;
// achar um solicitante real
const r = await fetch('https://api.desk.ms/Usuarios/lista',{method:'POST',headers:{Authorization:t,'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8'},body:'Dados='+encodeURIComponent(JSON.stringify({Pesquisa:'',Ativo:'S',Ordem:[]}))+'&App=Panel'});
const u = ((await r.json()).root||[]).find(x=>/deskmanager\.com|meajuda/i.test(JSON.stringify(x))) || ((await r.json()).root||[])[0];
const uid = String(u.Chave);
const cid = String(u.Cliente?.[0]?.id || '');
const url = tg + '&usuario_cod=' + uid + (cid?('&cliente_cod='+cid):'');
console.log('render via', url.replace(/token=[^&]+/,'token=***'));
const g = await fetch(url);
const html = await g.text();
console.log('HTTP', g.status, '| bytes', html.length);
console.log('tem <form id="form">:', html.includes('id="form"'));
console.log('tem collectItens:', html.includes('collectItens'));
console.log('tem "Configuração do formulário incompleta":', html.includes('incompleta'));
console.log('tem erro/exception visivel:', /Traceback|NameError|SyntaxError|"erro"/.test(html));
console.log('trecho titulo:', (html.match(/<title>[^<]*<\/title>/)||['(sem title)'])[0]);
