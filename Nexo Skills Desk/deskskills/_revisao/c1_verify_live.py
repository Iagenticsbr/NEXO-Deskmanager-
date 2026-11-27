import dm_deploy as dd
d8, f8, t = dd.pull('8238')
shell = {b['name']: b for b in f8['config']}['PARSE_External_MiniApp']['jsonata']
anc = ['homePerfil', 'renderCards', 'function setRole', 'id="roles"', 'id="cmdm"', 'function cmdWire', 'aplicarComando', 'MiaComando', 'HomePerfil', 'abrirRFQdossie', 'role="tablist"']
print('CASCA(8238) todas ancoras:', all(a in shell for a in anc), '| falta:', [a for a in anc if a not in shell])
d7, f7, _ = dd.pull('8784', t)
n7 = {b['name'] for b in f7['config']}
print('8784 HomePerfil+MiaComando:', 'PARSE_HomePerfil' in n7 and 'PARSE_MiaComando' in n7, '| tree:', 'CASE_HomePerfil' in f7['tree'] and 'CASE_MiaComando' in f7['tree'])
d5, f5, _ = dd.pull('8195', t)
h5 = {b['name']: b for b in f5['config']}['PARSE_Page_Html']['jsonata']
print('8195 open-rfq:', "nx==='open-rfq'" in h5)
