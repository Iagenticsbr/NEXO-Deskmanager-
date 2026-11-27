import json, re
f = json.loads(json.load(open('fresh/8276.json', encoding='utf-8'))['TMaestro']['Fluxo'])
b = next(x for x in f['config'] if x['name'] == 'PARSE_Page_Html')['jsonata']
open('x6_out.txt', 'w', encoding='utf-8').write(b)
out = open('x6_sum.txt', 'w', encoding='utf-8')
for m in re.finditer(r'<(h1|h2|h3)[^>]*>(.*?)</\1>|class="tab[^"]*"[^>]*>([^<]{2,40})<|<button[^>]*data-tab[^>]*>([^<]*)<|id="(sec_[a-z_]+|sc_[a-z_]+|p_[a-z_]+)"', b):
    out.write(str(m.groups()) + '\n')
out.write('\nlen %d\n' % len(b))
for pat in ['smtp', 'MasterData', 'fornecedor', 'Fornecedor', 'csv', 'CSV']:
    out.write('%s: %d\n' % (pat, b.count(pat)))
out.close()
