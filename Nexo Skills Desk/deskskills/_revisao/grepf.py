import json, re, sys
pat = re.compile(sys.argv[2], re.I)
d = json.load(open('fresh/%s.json' % sys.argv[1], encoding='utf-8'))
f = json.loads(d['TMaestro']['Fluxo'])
for b in f['config']:
    for k in ('jsonata', 'statement'):
        s = b.get(k) or ''
        for m in pat.finditer(s):
            print('[%s.%s @%d]' % (b['name'], k, m.start()), s[max(0, m.start() - 200):m.start() + 300].replace('\n', ' | '))
            print('---')
for c in f['constants']:
    if pat.search(c['key']):
        print('CONST', c['key'], str(c['value'])[:200])
