import html, io, re, urllib.request, zipfile
from simulator import BASE, fetch
from indeks import ISIN

def check(label, url, pattern):
    try:
        if not pattern:
            with urllib.request.urlopen(urllib.request.Request(url,method="HEAD"),timeout=15) as r:
                print(label,r.status,r.url.split("?")[0])
            return
        page = fetch(url).decode(errors="replace")
        page = re.sub(r'<(script|style)\b.*?</\1>', ' ', page, flags=re.I|re.S)
        body = ' '.join(html.unescape(re.sub('<[^>]*>', ' ', page)).split())
        print(label, body[:100])
        for m in list(re.finditer(pattern,body,re.I))[:10]:
            print(label,body[max(0,m.start()-90):m.end()+165])
    except Exception as e:
        print(label,str(e)[:100])

for region in ('no/nb','ie/en','us/en'):
    check(region,'https://legal.yahoo.com/'+region+'/yahoo/terms/otos/index.html',
          'automati|automati[sz]ed|automatisk|automatisert|scrap|redistribut|videreformidl')
check('finance','https://legal.yahoo.com/ie/en/yahoo/terms/product-atos/finance/index.html','distribut|automated|personal')
check('symbol','https://finance.yahoo.com/quote/OSEBX.OL/history/',None)
check('daily','https://query1.finance.yahoo.com/v8/finance/chart/OSEBX.OL?range=1mo&interval=1d',None)
check('index','https://www.euronext.com/en/euronext-indices/index-licensing-for-benchmarking','public display|redistribut|requires|licence is|license is|non-commercial')
check('oslo','https://live.euronext.com/en/product/indices/NO0007035327-XOSL','OSEBX GR|historical data|commercial use')
for period in ('PREVIOUS_TRADING_DAY','CURRENT_TRADING_DAY'):
    try:
        with zipfile.ZipFile(io.BytesIO(fetch(BASE+period+'/OSL'))) as z:
            rows=z.read('Trades_Equities.csv')
            print(period,z.namelist(),len(rows.splitlines()),'OSEBX ISIN matches', rows.count(ISIN.encode()))
    except Exception as e:
        print(period,str(e)[:100])
