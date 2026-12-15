import urllib.request, concurrent.futures, re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
def docs(url):
    try:
        with urllib.request.urlopen(url,timeout=16) as f:
            soup=BeautifulSoup(f.read(), 'html.parser')
            t=" ".join((soup.main or soup).stripped_strings)
            print(url,f.url,soup.title.get_text()[:90],f.headers.get('X-Frame-Options'),t[:130],re.findall(r'.{0,55}(?:custom data|own data|data feed|own symbol|export data|unsupported|not available|embed|free widget|oslo børs|OSEBX|attribution).{0,105}',t,re.I)[:7])
    except Exception as e: print(url,e)
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    def visit(url):
        p=b.new_page()
        try:
            p.goto(url,wait_until='domcontentloaded',timeout=14000)
            t=' '.join(p.locator('body').inner_text().split())
            print(url,p.title(),t[:120],re.findall('.{0,65}(?:own data|custom data|data feed|download data|data export|own symbol|free of charge|attribution|widget data|own series|watchlist|embed chart|embed widget).{0,130}',t,re.I)[:12])
        except Exception as e:print(str(e)[:120])
    for url in ['https://www.tradingview.com/widget-docs/faq/','https://www.tradingview.com/widget-docs/widgets/charts/mini-chart/','https://www.investing.com/webmaster-tools/live-chart','https://tradingeconomics.com/norway/stock-market']:
        visit(url)
    for w,h in [(242,110),(312,142),(634,280)]:
        p=b.new_page()
        p.route('http://localhost:8019/',lambda r:r.fulfill(content_type='text/html',body="""<div class="tradingview-widget-container" style="width:WIDTHpx;height:HEIGHTpx"><div class="tradingview-widget-container__widget"></div><div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/" target="_blank">Track all markets on TradingView</a></div>
<script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>{"width":WIDTH,"height":HEIGHT,"symbol":"OSL:OSEBX","interval":"D","theme":"dark","locale":"en","hide_top_toolbar":true,"hide_side_toolbar":true,"style":"3","backgroundColor":"#0b2039","allow_symbol_change":false}</script></div>""".replace('WIDTH',str(w)).replace('HEIGHT',str(h))))
        p.goto('http://localhost:8019/')
    p.wait_for_timeout(12000)
    for ctx in b.contexts[-3:]:
        p=ctx.pages[0]
        print('SIZE',p.locator('iframe').first.bounding_box(timeout=2000),p.frames[-1].locator('body').inner_text()[:180],p.frames[-1].locator('canvas').evaluate_all('els=>els.map(e=>[e.clientWidth,e.clientHeight])'))
    b.close()
