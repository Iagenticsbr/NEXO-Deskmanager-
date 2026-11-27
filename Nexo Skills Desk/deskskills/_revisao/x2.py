import json, re
d = json.load(open('fresh/8195.json', encoding='utf-8'))
f = json.loads(d['TMaestro']['Fluxo'])
h = [b for b in f['config'] if b['name'] == 'PARSE_Page_Html'][0]['jsonata']
print(len(h), h.count('chaveOperador'), h.count('nxQ'), h.count('Listar'))
i = 0
while True:
    i = h.find('chaveOperador', i)
    if i < 0:
        break
    print(i, h[max(0, i - 150):i + 230].replace('\n', ' '))
    print('--')
    i += 10
