from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
Thread(target=ThreadingHTTPServer(('127.0.0.1', 8061), SimpleHTTPRequestHandler).serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    p=b.new_page()
    p.on('pageerror',lambda e:print('ERROR',str(e)[:130]))
    p.goto('http://127.0.0.1:8061/')
    panel=p.locator('#comparison')
    svg=panel.locator('svg')
    svg.wait_for()
    assert not p.locator('iframe').count()
    old=panel.locator('table').inner_text()
    panel.get_by_role('button',name='OSEBX').click()
    chart=p.frame_locator('#comparison iframe').frame_locator('iframe')
    chart.get_by_text('Oslo Børs Benchmark GI Index',exact=False).first.wait_for(timeout=30000)
    p.wait_for_timeout(7000)
    for w in [1280,390,320]:
        p.set_viewport_size({'width':w,'height':860})
        p.wait_for_timeout(1500)
        t=chart.locator('body').inner_text()
        print('WIDGET',w,t[:200],chart.locator('canvas').first.bounding_box())
        assert 'Oslo Børs Benchmark GI Index' in t and chart.locator('canvas').first.is_visible()
        assert not svg.is_visible() and panel.locator('table').inner_text()==old
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    p.evaluate('refresh()')
    assert chart.locator('canvas').first.is_visible()
    panel.get_by_role('button',name='Per-BørsHai').click()
    assert svg.is_visible() and not p.locator('iframe').count()
    print('PASS')
    b.close()
