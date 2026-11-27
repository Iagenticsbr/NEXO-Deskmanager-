s = open('live/served_8195.html', encoding='utf-8').read()
i = s.find('async function boot')
out = s[i:i+2200] + "\n\n=====API=====\n"
j = s.find('async function api')
out += s[j:j+900] if j >= 0 else 'no api fn'
k = s.find('nx_chave_operador')
open('p4_out.txt', 'w', encoding='utf-8').write(out)
