import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, '/Maestro', {'Chave':'008784'}, extra={'Origem':'Construtor','App':'Ticket'}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d['TMaestro']['Fluxo'])
ph = next(b for b in fluxo['config'] if b['name']=='PARSE_Page_Html')
tem_aba = 'data-tab="aprovacoes"' in ph['jsonata']
tem_funcao = 'carregarPendenciasAprovador' in ph['jsonata']
with open('_iag34_check_deploy_front.txt', 'w', encoding='utf-8') as f:
    f.write('tem aba aprovacoes: %s\n' % tem_aba)
    f.write('tem funcao carregarPendencias: %s\n' % tem_funcao)
    f.write('len html: %d\n' % len(ph['jsonata']))
print('ok')
