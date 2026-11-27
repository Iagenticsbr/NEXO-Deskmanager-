import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, '/Maestro', {'Chave':'8238'}, extra={'Origem':'Construtor','App':'Ticket'}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d['TMaestro']['Fluxo'])
pa = next(b for b in fluxo['config'] if b['name']=='PARSE_App')
jz = pa['jsonata']
print('tem listar_aprovadores (funcao):', 'def listar_aprovadores' in jz)
print('tem listar_aprovadores (despacho):', 'listar_aprovadores' in jz)
print('tem aprovador_obrigatorio:', 'aprovador_obrigatorio' in jz)
print('len total:', len(jz))
