import sys, re
sys.argv = [sys.argv[0]] + sys.argv[1:]
exec(open("t_rfq.py", encoding="utf-8").read().split("W, H = int")[0])
W, H = int(sys.argv[1]), int(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:250])) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:250]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(1200)
    if W <= 768:
        pg.screenshot(path="shots/sh_%dx%d.png" % (W, H))
    pg.evaluate("navegar(1, null)"); pg.wait_for_timeout(8000)
    fr = pg.frame_locator("#frame_1")
    pg.screenshot(path="shots/rfq2_lista_%dx%d.png" % (W, H))
    cards = fr.locator(".rfq-card")
    # escolhe card com propostas > 0
    idx = 0
    for i in range(cards.count()):
        t = cards.nth(i).inner_text()
        m = re.search(r"Propostas (\d+)", t)
        if m and int(m.group(1)) > 0:
            idx = i; break
    print("card usado:", idx, cards.nth(idx).inner_text().replace("\n", " | ")[:100])
    cards.nth(idx).click(); pg.wait_for_timeout(6000)
    for tab in ["rc", "rfq", "forn", "mapa", "prop", "oc"]:
        fr.locator('.tab[data-tab="%s"]' % tab).click(); pg.wait_for_timeout(2500)
        pg.screenshot(path="shots/rfq2_%s_%dx%d.png" % (tab, W, H))
    print("\n".join(logs[:30]) or "sem erros de console")
    b.close()
