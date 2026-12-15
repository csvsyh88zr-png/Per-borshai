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
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    list(pool.map(docs,['https://www.tradingview.com/'+u for u in ['widget-docs/faq/','widget-docs/available-markets/','widget-docs/widgets/charts/advanced-chart/','symbols/OSL-OSEBX/','symbols/EURONEXT-OSEBX/']]+['https://live.euronext.com/en/product/indices/NO0007035327-XOSL','https://www.investing.com/webmaster-tools/live-chart','https://www.investing.com/indices/ose-benchmark','https://www.tradingeconomics.com/analytics/widgets.aspx','https://www.barchart.com/solutions/widgets']))
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    p=b.new_page()
    p.route('http://localhost:8019/',lambda r:r.fulfill(content_type='text/html',body="""<div class="tradingview-widget-container" style="width:340px;height:280px"><div class="tradingview-widget-container__widget"></div><div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/" target="_blank">Track all markets on TradingView</a></div>
<script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>{"width":340,"height":250,"symbol":"OSL:OSEBX","interval":"D","theme":"dark","locale":"en","hide_top_toolbar":true}</script></div>"""))
    p.on('pageerror',lambda e:print(str(e)[:130]))
    p.goto('http://localhost:8019/')
    p.wait_for_timeout(14000)
    for f in p.frames:
        print('FRAME',f.url[:110],f.locator('body').inner_text(timeout=3000)[:450],f.locator("canvas").count())
    b.close()
