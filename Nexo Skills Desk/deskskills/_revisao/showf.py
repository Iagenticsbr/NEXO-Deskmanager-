import json, re, sys
f = json.loads(json.load(open('fresh/%s.json' % sys.argv[1], encoding='utf-8'))['TMaestro']['Fluxo'])
b = next(x for x in f['config'] if x['name'] == sys.argv[2])['jsonata']
pat = sys.argv[3]
w = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
i = 0
n = 0
while n < int(sys.argv[5] if len(sys.argv) > 5 else 3):
    i = b.find(pat, i)
    if i < 0:
        break
    print('@%d' % i)
    print(b[max(0, i - 100):i + w])
    print('=========')
    i += len(pat)
    n += 1
