txt = open('_iag181_8195_page_html_jsonata.txt', encoding='utf-8').read()
idx = txt.find('function renderForn()')
trecho = txt[idx:idx+2600]
with open('_iag181_renderForn_completo.txt', 'w', encoding='utf-8') as f:
    f.write(trecho)
print('len=', len(trecho))
