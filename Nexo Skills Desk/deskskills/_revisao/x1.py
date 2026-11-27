import json, re
fr = json.load(open('nx_frames.json'))
print({k: re.sub(r'(?i)(token=)[^&]+', r'\1***', v)[:90] for k, v in fr.items()})
d = json.load(open('fresh/8195.json', encoding='utf-8'))
f = json.loads(d['TMaestro']['Fluxo'])
h = [b for b in f['config'] if b['name'] == 'PARSE_Page_Html'][0]['jsonata']
for m in re.finditer(r'nxQ|async function api\(|function api\(|W95=|function boot', h):
    print(m.start(), h[max(0, m.start() - 60):m.start() + 300].replace('\n', ' ')[:360])
    print('---')
