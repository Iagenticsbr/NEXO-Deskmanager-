s = open('t_shell3.py', encoding='utf-8').read()
a = '    print("\\n".join(logs[:30]) or "sem erros de console")'
assert s.count(a) == 1
b = '''    if "--click" in sys.argv:
        sel = sys.argv[sys.argv.index("--click") + 1]
        fr = pg.frame_locator("#v_" + sys.argv[sys.argv.index("--frame") + 1])
        fr.locator(sel).first.click(); pg.wait_for_timeout(1500)
        pg.screenshot(path="shots/%s_%s_click_%dx%d.png" % (tag, role, W, H))
'''
s = s.replace(a, b + a)
open('t_shell3.py', 'w', encoding='utf-8').write(s)
print('ok')
