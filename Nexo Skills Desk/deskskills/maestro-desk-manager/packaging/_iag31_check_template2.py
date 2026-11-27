import json
from _dm_conn import login, api_post, HOST_ENV
from _lzss import decode_template
t = login()
raw = api_post(t, '/Maestro', {'Chave':'8238'}, extra={'Origem':'Construtor','App':'Ticket'}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d['TMaestro']['Fluxo'])
consts = {c['key']: c.get('value','') for c in fluxo.get('constants', [])}
html = decode_template(consts.get('CST_FORM_TEMPLATE_LZSS',''))
tem_datalist = 'lista_aprovadores' in html
tem_js = 'carregarAprovadores' in html
with open('_iag31_check_template_final.txt', 'w', encoding='utf-8') as f:
    f.write('tem datalist marker: %s\n' % tem_datalist)
    f.write('tem carregarAprovadores: %s\n' % tem_js)
    f.write('len html: %d\n' % len(html))
print('ok')
