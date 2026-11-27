import json, urllib.parse, requests
from _dm_conn import login, HOST_API, _req

t = login()
dados = {
    'TTableCMaestro': {'Chave': '', 'Titulo': 'Teste_Isolamento_IAG31', 'App': 'Panel',
        'Anexo': 'N', 'AISearch': '0', 'AIRetorno': '0', 'DispBIs': '0', 'Kanban': '', 'CamposExtras': ''},
    'TPerms': [{'CodPerfil': '4', 'criar': 'S', 'editar': 'S', 'excluir': 'S', 'exportar': 'S', 'tipoview': '0', 'operador': '', 'Ex': '0'}],
    'TColunas': [{'name': '', 'type': 'text', 'label': 'Teste', 'description': '', 'grid': 'S', 'import': 'S', 'export': 'S', 'required': 'N', 'Ex': '0'}],
}
body = 'Dados=' + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + '&Menu=TablesCMaestro&App=Panel'
out = _req(HOST_API + '/TablesCMaestro', data=body, headers={'Authorization': t, 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'}, method='PUT')
resultados = ["Tabela criada: " + out]
chave = out.strip().strip('"')
H = {'Authorization': t, 'Content-Type': 'application/json'}
tid_r = requests.post(HOST_API + '/TablesCMaestro', headers=H, json={'Chave': chave}, timeout=20)
tt = tid_r.json().get('TTableCMaestro', {})
resultados.append("ID real: %s" % tt.get('ID'))
r2 = requests.put(HOST_API + '/TablesMaestro%d' % tt.get('ID'), headers=H, json={'TTableMaestro': {'Chave':'','Campo26':'teste'}}, timeout=20)
resultados.append("PUT teste: %d %s" % (r2.status_code, r2.text[:200]))
with open('_iag31_teste_isolamento.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(resultados))
print("concluido")
