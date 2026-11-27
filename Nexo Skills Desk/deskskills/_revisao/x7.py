import json, re, io
from dm_deploy import pull
d, f, t = pull("8451")
o = io.open('x7_out.txt', 'w', encoding='utf-8')
s = next(b for b in f['config'] if b['name'] == 'PARSE_Provisionar_Fornecedor')['jsonata']
for m in re.finditer(r'requests\.put\(', s):
    o.write('@%d: %s\n-----\n' % (m.start(), s[max(0, m.start() - 900):m.start() + 700]))
    break
o.close()
