"""Kjør med python3 oppdateringstest.py. Serveren tilbyr kun en midlertidig kopi."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import copy, which
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

from playwright.sync_api import sync_playwright


class Files(SimpleHTTPRequestHandler):
    fail = False

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/portfolio.json":
            sleep(.4)
            if Files.fail:
                return self.send_error(503)
        super().do_GET()


def check(browser, url, folder, width):
    page = browser.new_page(viewport={"width": width, "height": 850}, is_mobile=width < 600,
                            has_touch=width < 600)
    page.set_default_timeout(8000)
    requests = []
    errors = []
    page.on("request", lambda r: requests.append((r.method, r.url)))
    page.on("pageerror", lambda e: errors.append(e))
    page.goto(url)
    page.wait_for_selector("#refresh-time[datetime]")
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    button = page.locator("#refresh")
    stamp = page.locator("#refresh-time")
    before = stamp.get_attribute("datetime")
    original = page.locator("#history").inner_text()
    assert button.bounding_box()["x"] > width / 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    requests.clear()
    button.click()
    assert button.is_disabled()
    assert page.locator("#refresh svg").evaluate("svg=>getComputedStyle(svg).animationName") == "refresh-spin"
    page.wait_for_selector("#refresh:enabled")
    success = stamp.get_attribute("datetime")
    assert success != before and page.locator("#history").inner_text() == original
    assert sum(u.endswith("/portfolio.json") for _, u in requests) == 1
    assert all(m == "GET" and u.startswith(url) for m, u in requests)
    Files.fail = True
    button.click()
    page.wait_for_selector("#refresh-message.error")
    assert stamp.get_attribute("datetime") == success
    assert page.locator("#history").inner_text() == original
    Files.fail = False
    button.click()
    page.wait_for_selector("#refresh:enabled")
    assert not page.locator("#refresh-message").inner_text()

    # Publiser en ny versjon av både app og service worker i den private kopien.
    with (folder / "app.js").open("a") as f:
        f.write(f"\nwindow.testVersion={width}\n")
    worker = Path("sw.js").read_text()
    (folder / "sw.js").write_text(worker + f"\nself.onmessage=e=>e.source.postMessage({width})\n")
    with page.expect_navigation():
        button.click()
    page.wait_for_selector("#refresh-time[datetime]")
    assert page.evaluate("window.testVersion") == width
    assert page.evaluate("""() => new Promise(resolve=>{
        navigator.serviceWorker.addEventListener('message',e=>resolve(e.data),{once:true})
        navigator.serviceWorker.controller.postMessage('version')
        setTimeout(()=>resolve(null),2500)
    })""") == width
    assert page.locator("#history").inner_text() == original
    assert not errors, errors
    print(width, "OK")
    page.close()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        folder = Path(tmp)
        for pattern in ("*.html", "*.js", "*.svg", "*.png", "*.css", "*.webmanifest", "portfolio.json"):
            for path in Path(".").glob(pattern):
                copy(path, folder)
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(Files, directory=tmp)) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            browser = pw.chromium.launch(executable_path=which("chromium"))
            for width in (390, 1280):
                check(browser, f"http://127.0.0.1:{server.server_port}/", folder, width)
            browser.close()
            server.shutdown()
