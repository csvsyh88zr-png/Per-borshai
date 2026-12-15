"""Generer PDF fra den samme visningen som i appen, med arkivets data."""
from datetime import datetime
import json
import re
import shutil
from pathlib import Path


def export(page, path, destination):
    kind = path.stem.split("-")[-1]
    html = ("morgen" if kind=="morgen" else "kvelds")+"rapport.html"
    data = json.loads(path.read_text())
    if datetime.strptime(data["tid"], "%d.%m.%Y %H:%M").date().isoformat() != path.stem[:10]:
        raise ValueError("Feil arkivdato")

    def local(route):
        name = route.request.url.split("/")[-1]
        if name == "portfolio.json":
            route.fulfill(json={kind:data,"startkapital":json.loads(Path("portfolio.json").read_text())["startkapital"]})
        elif name in (html,"bors.svg","app.js","rapport.js","mobile.css","7BBA50A0-54A1-4C3C-995D-1B9509F00DFC.png"):
            route.fulfill(path=name)
        else:
            route.fulfill(status=404,body="")

    page.route("**/*",local)
    page.goto("http://localhost/"+html)
    page.wait_for_selector("#rapport .hero",timeout=5000)
    # Begrens størrelsen på den innebygde logoen i hver arkivfil.
    page.locator(".logo").evaluate("""async img => {
        await img.decode()
        const canvas=document.createElement('canvas')
        canvas.width=300
        canvas.height=Math.round(300*img.naturalHeight/img.naturalWidth)
        canvas.getContext('2d').drawImage(img,0,0,canvas.width,canvas.height)
        img.src=canvas.toDataURL('image/jpeg',.9)
        await img.decode()
    }""")
    page.set_viewport_size({"width":1040,"height":1400})
    page.locator("body").evaluate("body=>body.classList.add('snapshot')")
    image = destination.with_suffix(".jpg")
    if not image.exists():
        page.screenshot(path=str(image),quality=88,full_page=True)
    if destination.exists():
        return
    page.emulate_media(media="print")
    pdf = page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
    if len(pdf)<10000:
        raise ValueError("Ufullstendig PDF")
    destination.write_bytes(pdf)


def missing():
    for path in sorted(Path("rapporter").glob("*.json"),reverse=True):
        if re.fullmatch(r"\d{4}-\d\d-\d\d-(morgen|kveld)",path.stem) and not all(path.with_suffix(ext).exists() for ext in (".pdf",".jpg")):
            yield path


if __name__=="__main__":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        browser = pw.chromium.launch(executable_path=chrome)
        for path in list(missing())[:4]:
            page = browser.new_page()
            export(page,path,path.with_suffix(".pdf"))
            page.close()
        browser.close()
