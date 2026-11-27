import info from './maestro-info.json' with { type: 'json' };
const r = await fetch(info.tokenGet + '&operador_cod=4');
const h = await r.text();
console.log('HTTP', r.status, '| bytes', h.length);
console.log('title:', (h.match(/<title>[^<]*/) || [''])[0]);
console.log('tem input arquivo:', h.includes("id='arq'"));
console.log('OPCOD resolvido:', !h.includes('__OPCOD__'));
console.log('sem traceback:', !/Traceback|NameError|SyntaxError|"erro"/.test(h));
console.log('primeiros 160:', h.slice(0, 160));
