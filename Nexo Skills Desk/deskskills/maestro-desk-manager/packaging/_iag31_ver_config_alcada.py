import json, requests
from _dm_conn import login, HOST_API
t = login()
H = {'Authorization': t, 'Content-Type': 'application/json'}
r = requests.post(HOST_API + '/TablesMaestro5/lista', headers=H, json={'Pesquisa':'','Ativo':'1'}, timeout=20)
rows = (r.json() or {}).get('root', [])
out = []
out.append('total linhas: %d' % len(rows))
if rows:
    row = rows[0]
    out.append('Campo26 (alcada_categoria_ativo): %r' % row.get('Campo26'))
    out.append('Campo32 (aprovadores): %r' % (str(row.get('Campo32'))[:800]))
    out.append('Campo28 (alcada_equipe_ativo): %r' % row.get('Campo28'))
    out.append('Campo56 (gestor_requisitante_ativo): %r' % row.get('Campo56'))
with open('_iag31_config_alcada_atual.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('ok')
