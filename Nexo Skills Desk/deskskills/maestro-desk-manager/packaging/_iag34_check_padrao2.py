import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, '/Maestro', {'Chave':'008784'}, extra={'Origem':'Construtor','App':'Ticket'}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d['TMaestro']['Fluxo'])
blocos = {b['name']: b for b in fluxo['config']}

ANCORA = (
    '  indice = memoria.get("PARSE_Config28", {}).get("indice_chaves_28", []) or []\n'
    '  linhas = []\n'
    '  for ch in indice:\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=15)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    if row.get("Campo26"):\n'
    '     linhas.append(row)\n'
    '   except Exception:\n'
    '    pass\n'
)
with open('_iag34_check_padrao2.txt', 'w', encoding='utf-8') as f:
    for nome in ('PARSE_ListarCompradoresConfig', 'PARSE_SalvarComprador', 'PARSE_RemoverComprador'):
        jz = blocos[nome]['jsonata']
        f.write('%s -> count=%d\n' % (nome, jz.count(ANCORA)))
print('ok')
