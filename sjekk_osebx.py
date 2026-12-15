"""Kontroller en godkjent kilde mot forsiden uten å skrive portefølje eller rapporter."""
import json
import os
import shutil
from datetime import date, datetime
from indeks import manual_closes
from simulator import OSLO, close
from pathlib import Path

from playwright.sync_api import sync_playwright


def check():
    state = json.loads(Path("portfolio.json").read_text())
    closes = manual_closes(Path("osebx-manuell.csv"),date(2026,12,11),datetime.now(OSLO),close)
    if state["osebx"].get("kilde"):
        closes.update(json.loads(Path("osebx.json").read_text()).get("closes", {}))
    index = state["osebx"]
    points = index["serie"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(service_workers="block")
        page.goto(os.getenv("TEST_URL", "http://127.0.0.1:8061/"))
        panel = page.locator("#comparison")
        curve = panel.locator('svg path[stroke="#ffce56"]')
        panel.locator("svg").wait_for(state="visible", timeout=5000)
        if not closes:
            assert panel.get_by_role("button",name="OSEBX").is_visible()
            assert curve.count() == 0 and "mangler verifiserte sluttverdier" in panel.inner_text()
            raise SystemExit("Tom historikk. Grafen viser korrekt at OSEBX mangler.")
        assert index["fra"] == "2026-12-11" and len(points) >= 2
        assert index["dato"] == state["dato"] and not index["status"]
        base = closes[index["fra"]]
        assert panel.locator(".compare-chart button, .compare-chart iframe").count() == 0
        for point in points:
            assert point["indeksprosent"] == 100 * (closes[point["dato"]] / base - 1)
            assert point["indeks"] == round(state["startkapital"] * closes[point["dato"]] / base, 2)
        curve.wait_for(state="visible", timeout=5000)
        assert curve.get_attribute("d").count("L") == len(points) - 1
        green = panel.locator('svg path[stroke="#44e5a0"]')
        assert green.get_attribute("d").split("L")[0] == curve.get_attribute("d").split("L")[0]
        assert "0 %" in panel.locator("svg").text_content()
        portfolio = 100 * (points[-1]["verdi"] / state["startkapital"] - 1)
        rows = panel.locator("tbody tr")
        for row, value, unit in ((1, index["total"], "%"),
                                 (2, portfolio - index["total"], "pp")):
            expected = page.evaluate("value => signed(value)", value)
            assert rows.nth(row).locator("td").last.inner_text() == expected + " " + unit
        print(index.get("kilde","Manuell CSV"), index["dato"], index["slutt"], len(points), "børsdager")
        browser.close()


if __name__ == "__main__":
    check()
