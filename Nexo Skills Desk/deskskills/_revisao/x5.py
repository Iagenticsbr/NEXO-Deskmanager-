import json
f = json.loads(json.load(open('fresh/8784.json', encoding='utf-8'))['TMaestro']['Fluxo'])
b = next(x for x in f['config'] if x['name'] == 'PARSE_Page_Html')['jsonata']
open('x5_out.txt', 'w', encoding='utf-8').write(b)
print(f['tree'][:3000])
