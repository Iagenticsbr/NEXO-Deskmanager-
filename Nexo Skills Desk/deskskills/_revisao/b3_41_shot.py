import sys, json, base64, urllib.request, ssl, time, hmac, hashlib
from playwright.sync_api import sync_playwright
sys.argv = ["x", "master", "1366", "900"]
exec(open("t_shell3.py", encoding="utf-8").read().split("with sync_playwright()")[0])

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 900})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:200])) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:200]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(13000)
    pg.click('.ni[data-id="rfq"]'); pg.wait_for_timeout(8000)
    fr = pg.frame_locator("#v_rfq")
    fr.locator("button:has-text('Templates de e-mail')").first.click()
    pg.wait_for_timeout(1500)
    # scroll the modal body to reveal MIA + preview
    try:
        fr.locator("#t_mia_desc").scroll_into_view_if_needed()
    except Exception:
        pass
    pg.wait_for_timeout(500)
    # type a phrase and generate
    try:
        fr.locator("#t_mia_desc").fill("convite cordial para cotar 100 notebooks com prazo curto")
        fr.locator("button:has-text('Gerar com a MIA')").first.click()
        pg.wait_for_timeout(9000)
        fr.locator("#t_prev").scroll_into_view_if_needed()
        pg.wait_for_timeout(500)
    except Exception as e:
        logs.append("MIA click err: %s" % str(e)[:120])
    pg.screenshot(path="shots/b3_41_editor_mia_1366x900.png")
    print("\n".join(logs) or "sem erros de console")
    b.close()
