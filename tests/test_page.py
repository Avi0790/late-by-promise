import json
import os

import pytest

from db import ROOT

sync = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module", params=[1280, 390])
def page(request):
    with sync.sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        g = b.new_page(viewport={"width": request.param, "height": 900})
        g.errors = []
        g.on("pageerror", lambda e: g.errors.append(str(e)))
        g.goto((ROOT / "site/index.html").as_uri())
        yield g
        b.close()


def test_opens_without_errors_or_sideways_scroll(page):
    assert page.errors == []
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator("svg").count() == 4


def test_slider_shows_the_measured_values(page):
    p = json.loads((ROOT / "results/promise.json").read_text())
    c = sorted(p["curves"]["model"], key=lambda x: x["late"])
    a, b = next((a, b) for a, b in zip(c, c[1:]) if a["late"] <= 0.1 <= b["late"])
    want = a["days"] + (b["days"] - a["days"]) * (0.1 - a["late"]) / (b["late"] - a["late"])
    page.locator("#r").fill("10")
    assert page.locator("#out b").first.inner_text() == f"{want:.1f}"


def test_slider_works_with_the_keyboard(page):
    page.locator("#r").fill("7")
    page.locator("#r").press("ArrowRight")
    assert page.locator("#rv").inner_text() == "7.1%"
