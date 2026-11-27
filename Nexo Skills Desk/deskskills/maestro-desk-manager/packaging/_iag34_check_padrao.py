import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, '/Maestro', {'Chave':'008784'}, extra={'Origem':'Construtor','App':'Ticket'}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d['TMaestro']['Fluxo'])
blocos = {b['name']: b for b in fluxo['config']}
padrao = '  indice = memoria.get("PARSE_Config28", {}).get("indice_chaves_28", []) or []\n'
with open('_iag34_check_padrao.txt', 'w', encoding='utf-8') as f:
    for nome in ('PARSE_ListarCompradoresConfig', 'PARSE_SalvarComprador', 'PARSE_RemoverComprador'):
        jz = blocos[nome]['jsonata']
        f.write('%s -> tem padrao exato: %s\n' % (nome, padrao in jz))
print('ok')
