import html, io, re, pypdf
from simulator import fetch
for url in ['https://legal.yahoo.com/no/no/yahoo/terms/otos/index.html','https://legal.yahoo.com/ie/en/yahoo/terms/otos/index.html','https://www.euronext.com/en/euronext-indices/index-licensing-for-benchmarking','https://live.euronext.com/en/terms-of-use','https://www.euronext.com/media/9268/download']:
    try:
        raw=fetch(url)
        if raw.startswith(b'%PDF'):
            body=' '.join(' '.join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(raw)).pages).split())
            print(url,body[:2600])
        else:
            page=re.sub(r'<(script|style)\b.*?</\1>', ' ',raw.decode(errors='replace'),flags=re.I|re.S)
            body=' '.join(html.unescape(re.sub('<[^>]*>', ' ', page)).split())
            print(url,body[:55])
            if 'yahoo' in url:
                for m in list(re.finditer('scrapers|automatisert|skraping|European Economic Area',body,re.I))[:3]:
                    print(body[m.start()-185:m.end()+155])
            else:
                for m in list(re.finditer('benchmarking|reproduc|redistribut|personal use|prior written|automated|non-commercial',body,re.I))[-7:]:
                    print(body[m.start()-55:m.end()+180])
    except Exception as e:
        print(url,str(e)[:100])
