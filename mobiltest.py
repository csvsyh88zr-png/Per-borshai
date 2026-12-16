"""Kjør med Playwright mot lokal http.server. Skriver kun til valgt eksempelmappe."""
import json
import os
import shutil
import sys
from tempfile import TemporaryDirectory
from test_morgentreff import cycle
from test_indeks import Index
from pathlib import Path
from playwright.sync_api import sync_playwright
from rapport import breadth


def example(p):
    day = p["dato"]
    evening = dict(tid=p["sist_oppdatert"], verdi=p["portefoljeverdi"], resultat=p["dagens_resultat"],
                   kilde=p["morgen"]["kilde"], handler=[h for h in p["handler"] if h["tid"].startswith(day)],
                   kurser={k:q["kurs"] for k,q in p["kurser"].items() if q["tid"].startswith(day)},
                   eksempel="Foreløpig eksempel basert på siste lagrede måling. Handelen var ikke avsluttet.")
    for k in ("feil","statistikk","kontanter","beholdning","avkastning","referanse","hendelser","navn"):
        if k in p:
            evening[k] = p[k]
    evening["bredde"] = breadth(evening)
    return evening


def check_import(browser, state, width):
    # Bruk den eksisterende regneprøven i en privat kontekst, uten å endre arkivet.
    page = browser.new_page(viewport={"width":width, "height":844}, service_workers="block")
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(e))
    fixture = Index()
    fixture.setUp()
    points = fixture.load()
    for point in points["serie"]:
        point.update(slutt=None, tid=None, indeks=None, indeksprosent=None)
    points.update(kilde=None, dag=None, total=None, tid=None, slutt=None)
    page.route("**/portfolio.json", lambda route: route.fulfill(json=dict(state, osebx=points)))
    page.goto(os.getenv("TEST_URL","http://127.0.0.1:8061/")+"index.html")
    panel = page.locator("#comparison")
    yellow = panel.locator('svg path[stroke="#ffce56"]')
    page.wait_for_selector("#history .trade",state="attached")
    history = page.locator("#history").inner_text()
    page.click("#osebx-editor > summary")
    assert not yellow.count()
    page.fill("#osebx-date", "2026-12-11")
    page.fill("#osebx-level", "100,00")
    page.click("#osebx-entry button")
    assert "(1)" in page.inner_text("#osebx-count")
    assert not yellow.count()

    def upload(content):
        page.set_input_files("#osebx-file", dict(name="test.csv", mimeType="text/csv", buffer=content))
    upload(b"dato;sluttverdi\n14.12.2026;110,0\n12.12.2026;121")
    page.wait_for_selector("#osebx-note.loss")
    assert "(1)" in page.inner_text("#osebx-count")
    # To manuelle sluttkurser skal alene gi to synlige linjer i samme SVG.
    page.fill("#osebx-date", "2026-12-14")
    page.fill("#osebx-level", "110,00")
    page.click("#osebx-entry button")
    graph = panel.locator(".compare-chart svg")
    assert graph.count() == 1
    paths = []
    for color in ("#44e5a0", "#ffce56"):
        line = graph.locator(f'path[stroke="{color}"]')
        assert line.is_visible() and line.evaluate("el => el.getTotalLength() > 0")
        paths.append(line.get_attribute("d"))
    assert paths[0] != paths[1] and paths[0].split("L")[0] == paths[1].split("L")[0]
    assert "−9,50 pp" in panel.inner_text()
    assert not panel.locator(".compare-chart button, iframe").count()
    assert page.locator("#history").inner_text() == history
    page.reload()
    yellow.wait_for()
    page.click("#osebx-editor > summary")
    assert "(2)" in page.inner_text("#osebx-count")
    upload(b"Date,Close\n2026-12-14,110.0\n2026-12-15,121")
    yellow.wait_for()
    assert "−19,00 pp" in panel.inner_text()
    assert panel.locator(".compare-chart svg").count()==1
    assert not panel.locator(".compare-chart button, iframe").count()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    with page.expect_download() as download:
        page.click("#osebx-export")
    saved = download.value.path().read_bytes()
    assert "2026-12-15;121" in saved.decode("utf-8-sig")
    page.reload()
    yellow.wait_for()
    page.click("#osebx-editor > summary")
    page.click("#osebx-count")
    page.once("dialog", lambda d: d.accept())
    page.click('#osebx-list button[aria-label$="2026-12-11"]')
    assert not yellow.count()
    upload(saved)
    yellow.wait_for()
    assert not errors,errors
    page.close()
    print(width, "OSEBX-import OK")


def check_radar(page):
    from radar import UNIVERSE,coverage
    from datetime import datetime, timedelta, timezone
    from utstedernytt import PLT, LABEL
    now=datetime(2026,12,16,12,tzinfo=timezone.utc)
    sample=dict(radarnavn={code:dict(isin=code,ticker=t,navn=name) for code,_,t,name in UNIVERSE})
    item=dict(mal=PLT,tid=(now-timedelta(minutes=22)).isoformat(),hentet=now.isoformat(),
              kilde=LABEL,url="https://example.org/1")
    coverage(sample,now,{"Brønnøysundregistrene":dict(ok=True,keys=["NO0010096985"]),
                         LABEL:dict(ok=True,keys=[PLT])},[item])
    from offentlige import notice
    from radar import rank
    from analyse import weighted
    prot = "NO0010209331"
    data = notice(prot,"Testkontrakt","https://example.org/test",now.date(),now,"EU · TED","Kontrakt",1)
    item2 = rank(weighted([dict(data,oppgitt="125 DKK")],now),{}, {})[0]
    item2["beslutning"] = "Kun informasjon"
    sample["hendelser"] = [item2]
    coverage(sample,now,sample["radar"]["kilder"],[item,item2])
    page.evaluate("state=>newsRadar(state)",sample)
    assert "125 DKK" in page.inner_text("#radar")
    assert "Kildedato" in page.inner_text("#radar")
    assert "Kun informasjon" in page.inner_text("#radar")
    page.locator("#radar summary").first.click()
    rows=page.locator(".radar-company")
    rows.first.wait_for()
    assert rows.count()==len(UNIVERSE)
    page.locator("#radar input").fill("PLT")
    assert rows.count()==1 and "22 min" in rows.inner_text()
    page.locator("#radar input").fill("PROT")
    assert rows.count()==1 and "ikke målbar" in rows.inner_text()
    page.locator("#radar input").fill("EQNR")
    assert "ikke målbar" in rows.inner_text() and "registerkontroll" in rows.inner_text()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")


def test(out):
    state = json.loads(Path("portfolio.json").read_text())
    if not state.get("kveld"):
        state["kveld"] = example(state)
    morning = next(x for x in state["arkiv"] if x.endswith("-morgen.json"))
    with TemporaryDirectory() as tmp:
        test_evening = cycle(Path(tmp))["kveld"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        for width in (320, 1280):
            check_import(browser, state, width)
        for width in (320, 375, 390, 430):
            page = browser.new_page(viewport={"width":width, "height":844}, is_mobile=True, has_touch=True)
            errors = []
            page.on("pageerror", lambda e: errors.append(e))
            page.route("**/portfolio.json", lambda route: route.fulfill(json=state))
            for url in ("index.html","morgenrapport.html","morgenrapport.html?rapport="+morning,"kveldsrapport.html"):
                page.goto(os.getenv("TEST_URL","http://127.0.0.1:8061/")+url)
                if url=="index.html":
                    page.wait_for_selector("#history .row",state="attached",timeout=4000)
                    buttons=page.locator(".reports .report-link")
                    assert buttons.count()==2
                    left,right=[button.bounding_box() for button in buttons.all()]
                    assert left["y"]==right["y"] and left["x"]<right["x"]
                    assert left["width"]==right["width"] and left["height"]==right["height"]
                    assert page.locator(".logo + .reports").count()==1
                    assert page.evaluate("document.querySelector('#archive').getBoundingClientRect().bottom <= document.querySelector('.card').getBoundingClientRect().top")
                    for i,kind in enumerate(("morgen","kveld")):
                        button=buttons.nth(i)
                        assert button.locator("img").evaluate("img=>img.naturalWidth>0")
                        assert button.locator("small").inner_text()==state[kind]["tid"].replace(" "," · ")
                        assert button.get_attribute("href")==("morgenrapport.html" if i==0 else "kveldsrapport.html")
                    if width==390:
                        page.screenshot(path=out/"hovedside.png")
                    page.click("#strategy summary")
                    assert page.locator("#variants article").count()==5
                    assert "Fast 10 %" in page.inner_text("#variants")
                    assert "Kurtasje" in page.inner_text("#variants")
                    page.evaluate("""strategyTest({serie:[
                      {dato:'2026-12-14',slutt:100},{dato:'2026-12-16',lokaltNiva:102,manuell:true}]})""")
                    assert "+2,00 %" in page.inner_text("#trial")
                    assert page.inner_text("#variants").count("Mot OSEBX")==5
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.evaluate("strategyTest({serie:[]})")
                    assert "OSEBX mangler" in page.inner_text("#trial")
                    page.evaluate("""p=>{
                       p.fordringer=84
                       p.hendelsesbok={test:{ticker:'EQNR',ex:'2026-12-16',antall:10,krav:84,
                           betaling:'2026-12-18',type:'utbytte',kilder:['https://example.org/']}}
                       render(p)
                    }""",state)
                    page.click("#corporate summary")
                    assert "utbetales 2026-12-18" in page.inner_text("#corporate")
                    assert "ikke disponibelt" in page.inner_text("#corporate")
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    check_radar(page)
                    page.click("#archive summary")
                    links=page.locator("#archive-list a")
                    assert links.count()==len(state["arkiv"])
                    for link in links.all():
                        route,filename=link.get_attribute("href").split("?rapport=")
                        assert filename in state["arkiv"]
                        assert route==("morgenrapport.html" if filename.endswith("-morgen.json") else "kveldsrapport.html")
                    page.click("#archive summary")
                    assert page.locator("#positions .holding").count() == len(state["beholdning"])
                    assert page.locator("#history .trade").count() == len(state["handler"])
                    for index, position in enumerate(state["beholdning"]):
                        card = page.locator("#positions .holding").nth(index)
                        assert position["ticker"] not in card.inner_text() or len(position["ticker"]) < 12
                        if position.get("kurs") and position.get("inngang"):
                            delta = position["kurs"] - position["inngang"]
                            tone = "gain" if delta > 0 else "loss" if delta < 0 else "flat"
                            assert card.locator(".profit."+tone).count() == 1
                            assert "%" in card.inner_text()
                    for query,expected in [("kurs EQNR","kr"),("kurs EQNR i morgen","mangler"),("handler NAS","")]:
                        page.fill("#question",query)
                        page.click("#search button")
                        assert page.inner_text("#answer") and expected in page.inner_text("#answer")
                else:
                    page.wait_for_selector("#rapport h3",timeout=4000)
                    kind = "kveld" if url.startswith("kvelds") else "morgen"
                    report = state[kind] if "?" not in url else json.loads((Path("rapporter")/morning).read_text())
                    assert page.locator(".positions tbody tr").count() == len(report.get("beholdning", []))
                    if width==390 and "?" not in url:
                        stem = "-".join(reversed(report["tid"][:10].split(".")))+"-"+kind
                        for selector, ext in [("#save","pdf"),("#picture","jpg")]:
                            expected = Path("rapporter")/(stem+"."+ext)
                            if expected.exists():
                                with page.expect_download(timeout=6000) as download:
                                    page.click(selector, timeout=5000)
                                assert download.value.path().read_bytes()==expected.read_bytes()
                    raw = page.locator("#rapport > details").last
                    assert not raw.locator("pre").is_visible()
                    if width==390 and "?" not in url:
                        # Selvstendige, statiske HTML-filer uten automatisk oppdatering.
                        html = page.evaluate("""() => {
                            const root=document.documentElement.cloneNode(true)
                            root.querySelectorAll('script,link,img,header a,#tools,#rapport>details:first-child').forEach(e=>e.remove())
                            return '<!doctype html>'+root.outerHTML
                        }""")
                        css = Path("mobile.css").read_text()
                        (out/url).write_text(html.replace("</head>",f"<style>{css}</style></head>"))
                        page.screenshot(path=out/url.replace(".html",".png"))
                    raw.locator("summary").first.click()
                    raw.locator("summary").last.click()
                    assert raw.locator("pre").is_visible()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),url
                assert not errors,errors
                print(width,url)
            # Isolert regnetest etter visning av de faktiske rapportene.
            fixture = Index()
            fixture.setUp()
            page.evaluate("""data => {
              const target=document.createElement('div')
              target.id='comparison-test'
              document.body.append(target)
              showComparison(target,data,data.dato,1.492537,2,20000)
            }""", fixture.from_archive())
            panel = page.locator("#comparison-test")
            assert "−8,51 pp" in panel.inner_text() and "−19,00 pp" in panel.inner_text()
            chart = panel.locator(".compare-chart")
            assert chart.locator("svg").count()==1 and not chart.locator("button,iframe").count()
            assert "0 %" in chart.inner_text() and "−19,00 pp" in chart.inner_text()
            paths = [chart.locator(f'path[stroke="{color}"]').get_attribute("d")
                     for color in ("#44e5a0", "#ffce56")]
            assert paths[0].split("L")[0] == paths[1].split("L")[0]
            assert all(path.count("L")==2 for path in paths)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.evaluate("""data => {
              const target=document.querySelector('#comparison-test')
              target.replaceChildren()
              const series=sharedReturns(data,20000)
              series[1].indeks=null
              comparisonChart(target,series,true)
            }""", fixture.load())
            assert chart.locator('path[stroke="#ffce56"]').get_attribute("d").count("M")==2
            assert chart.locator('path[stroke="#44e5a0"]').get_attribute("d").count("M")==1
            del fixture.data["closes"]["2026-12-14"]
            assert page.evaluate("index=>sharedReturns(index,20000)", fixture.load()) is None
            del fixture.data["closes"]["2026-12-11"]
            assert page.evaluate("index=>sharedReturns(index,20000)", fixture.load()) is None
            # Isolert visningstest av nye rapportfelt, uten å endre arkiv eller eksport.
            for kind in ("morgen", "kveld"):
                page.evaluate("""([report,morning]) => {
                  report.fordringer=84
                  report.utdelinger=[{ticker:'EQNR',krav:84,betaling:'2026-12-18',type:'utbytte',kilder:['https://example.org/']}]
                  report.rotasjon={antall:2,malt:1,bedre:1,netto:12.5,
                    dagens:{grunn:'Test av bytte',forskjell:12.5}}
                  const box=document.querySelector('#rapport')
                  box.replaceChildren()
                  narrative(box,report,morning)
                }""", [state[kind], kind=="morgen"])
                assert "utbetales 2026-12-18" in page.inner_text("#rapport")
                assert "1 av 1 målte bytter" in page.inner_text("#rapport")
                assert "12,50" in page.inner_text("#rapport")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.evaluate("""report => {
              const box=document.querySelector('#rapport')
              box.replaceChildren()
              narrative(box,report,false)
            }""", test_evening)
            part = page.locator("#rapport section").filter(has_text="Traff morgenanalysen?").last
            assert "I dag · 50 %" in part.inner_text() and "Siden oppstart · 50 %" in part.inner_text()
            assert part.locator("strong.gain").inner_text() == "Treff"
            assert part.locator("strong.loss").inner_text() == "Bom"
            assert "Ikke målt" in part.inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors,errors
            page.close()


if __name__=="__main__":
    destination=Path(sys.argv[1])
    destination.mkdir(exist_ok=True)
    if destination.resolve()==Path.cwd():
        raise ValueError("Bruk egen eksempelmappe")
    test(destination)
