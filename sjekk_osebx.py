"""Kontroller en godkjent kilde mot forsiden uten å skrive portefølje eller rapporter."""
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from indeks import comparison
from simulator import OSLO, close, fetch, previous


def check():
    state = json.loads(Path("portfolio.json").read_text())
    if state["dato"] not in state["dagshistorikk"]:
        raise SystemExit("Kjør etter kveldsrapporten på en børsdag.")
    now = datetime.now(OSLO)
    if state["dato"] != str(now.date()):
        raise SystemExit("Dagens kveldsrapport mangler.")
    index = comparison(state, now, True, fetch, close, previous)
    if index["status"]:
        raise SystemExit(index["status"])
    points = index["serie"]
    if (index["fra"] != "2026-12-11" or len(points) < 2 or
            any(p["indeks"] is None or p["verdi"] is None for p in points)):
        raise SystemExit("Ufullstendig sammenligningsperiode.")
    state["osebx"] = index
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(service_workers="block")
        page.route("**/portfolio.json", lambda route: route.fulfill(json=state))
        page.goto(os.getenv("TEST_URL", "http://127.0.0.1:8061/"))
        panel = page.locator("#comparison")
        curve = panel.locator('svg path[stroke="#ffce56"]')
        curve.wait_for(state="visible", timeout=5000)
        assert curve.get_attribute("d").count("L") == len(points) - 1
        rows = panel.locator("tbody tr")
        for row, value, unit in ((1, index["total"], "%"),
                                 (2, state["avkastning"] - index["total"], "pp")):
            expected = page.evaluate("value => signed(value)", value)
            assert rows.nth(row).locator("td").last.inner_text() == expected + " " + unit
        print(index["kilde"], index["dato"], index["slutt"], len(points), "børsdager")
        browser.close()


if __name__ == "__main__":
    check()
