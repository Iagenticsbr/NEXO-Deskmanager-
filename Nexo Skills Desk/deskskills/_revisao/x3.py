import sys, io
s = open('live/8238_form_template.html', encoding='utf-8').read()
out = io.open('x3_out.txt', 'w', encoding='utf-8')
for pat, w in (('id="lbl_aprovador"', 900), ('let APROVADORES', 1800)):
    i = s.find(pat)
    out.write('%s @%d\n' % (pat, i))
    out.write(s[max(0, i - 200):i + w] + '\n=======\n')
out.close()
