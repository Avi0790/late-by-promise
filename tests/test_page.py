import csv
import json
import os

import pytest

from business import DEFAULTS, scenario
from db import ROOT, connect

sync = pytest.importorskip("playwright.sync_api")
VIEWS = ["story", "explore", "sellers", "simulator", "method"]


@pytest.fixture(scope="module", params=[1280, 820, 390])
def page(request):
    with sync.sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        g = b.new_page(viewport={"width": request.param, "height": 900})
        g.errors, g.requests = [], []
        g.on("pageerror", lambda e: g.errors.append(str(e)))
        g.on("request", lambda r: g.requests.append(r.url))
        g.goto((ROOT / "site/index.html").as_uri())
        yield g
        b.close()


def show(page, view):
    page.locator(f'nav [data-go="{view}"]').click()
    page.wait_for_timeout(60)


def number(page, label):
    return page.locator(f'#nums div:has(span:text-is("{label}")) b').inner_text()


def test_every_view_opens_and_fits(page):
    for v in VIEWS:
        show(page, v)
        assert page.locator(f'[data-view="{v}"]').is_visible()
        assert page.locator("[data-view]:visible").count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), v
        assert not page.locator(f'[data-view="{v}"]').get_by_text("NaN").count() and not page.locator(f'[data-view="{v}"]').get_by_text("undefined").count()
    assert page.errors == []


def test_works_offline(page):
    assert [u for u in page.requests if not u.startswith(("file:", "data:"))] == []


def test_chart_labels_stay_inside(page):
    show(page, "story")
    bad = page.evaluate("""() => [...document.querySelectorAll('[data-view=story] svg text')].filter(t => { const a = t.getBoundingClientRect(); return a.right > innerWidth + 1 || a.left < -1 }).map(t => t.textContent)""")
    assert bad == []


def test_slider_matches_the_measured_curve(page):
    show(page, "story")
    c = sorted(json.loads((ROOT / "results/promise.json").read_text())["curves"]["model"], key=lambda x: x["late"])
    a, b = next((a, b) for a, b in zip(c, c[1:]) if a["late"] <= 0.1 <= b["late"])
    page.locator("#r").fill("10")
    assert page.locator("#out b").first.inner_text() == f"{a['days'] + (b['days'] - a['days']) * (0.1 - a['late']) / (b['late'] - a['late']):.1f}"
    page.locator("#r").fill("2")
    assert "not measured at this rate" in page.locator("#out").inner_text()
    page.locator("#r").press("ArrowRight")
    assert page.locator("#rv").inner_text() == "2.1%"


def test_filters_match_the_database(page):
    show(page, "explore")
    page.locator("#f0").select_option(label="Feb 2018")
    page.locator("#f1").select_option(label="Apr 2018")
    page.locator("#fc").select_option(label="Rio de Janeiro")
    page.locator("#fs").select_option(label="São Paulo")
    with connect() as c:
        n, late, days, v1 = c.execute("SELECT count(*), avg(is_late::int), avg(promised_days), avg((actual_days > v1_days)::int) FROM mart.delivery LEFT JOIN mart.policy_order USING (order_id) WHERE customer_state = 'RJ' AND seller_state = 'SP' AND purchased_at >= '2018-02-01' AND purchased_at < '2018-05-01'").fetchone()
    assert number(page, "Orders") == f"{n:,}"
    assert number(page, "Late") == f"{100 * float(late):.1f}%"
    assert number(page, "Days promised") == f"{float(days):.1f}"
    assert f"{100 * float(v1):.1f}%" in page.locator("#extable tr:nth-child(2)").inner_text()
    page.locator("#reset").click()
    assert number(page, "Orders") == f"{json.loads((ROOT / 'results/findings.json').read_text())['orders']:,}"


def test_row_click_filters_and_empty_choice_is_explained(page):
    show(page, "explore")
    page.locator("#reset").click()
    page.locator("#breakdown tbody button").first.click()
    assert page.locator("#fc").input_value() != "-1"
    page.locator("#reset").click()
    c = json.loads((ROOT / "results/cube.json").read_text())
    used = {tuple(r.split(",")[1:3]) for r in c["rows"]}
    a, b = next((i, j) for i in range(len(c["customer_states"])) for j in range(len(c["seller_states"])) if (str(i), str(j)) not in used)
    page.locator("#fc").select_option(value=str(a))
    page.locator("#fs").select_option(value=str(b))
    assert "No orders match" in page.locator("#breakdown").inner_text()
    page.locator("#reset").click()


def test_period_cannot_be_turned_around(page):
    show(page, "explore")
    page.locator("#f1").select_option(label="Mar 2017")
    page.locator("#f0").select_option(label="Jun 2018")
    assert page.locator("#f1").input_value() == page.locator("#f0").input_value()
    page.locator("#reset").click()


def test_download_matches_the_table(page):
    show(page, "explore")
    page.locator("#reset").click()
    with page.expect_download() as d:
        page.locator("#csv").click()
    rows = list(csv.DictReader(open(d.value.path(), encoding="utf-8")))
    assert sum(int(r["orders"]) for r in rows) == json.loads((ROOT / "results/findings.json").read_text())["orders"]


def test_table_sorts_both_ways(page):
    show(page, "explore")
    page.locator('#breakdown th button:has-text("Late")').first.click()
    a = page.locator("#breakdown tbody tr td:nth-child(3)").all_inner_texts()
    page.locator('#breakdown th button:has-text("Late")').first.click()
    b = page.locator("#breakdown tbody tr td:nth-child(3)").all_inner_texts()
    f = lambda v: [float(x.strip("%")) for x in v]
    assert f(a) == sorted(f(a), reverse=True) and f(b) == sorted(f(b))


def test_map_leads_to_the_same_orders(page):
    show(page, "story")
    page.locator('#map path[data-s="BA"]').press("Enter")
    page.locator('#mapnote [data-open="BA"]').click()
    s = next(x for x in json.loads((ROOT / "results/operations.json").read_text())["regions"]["states"] if x["state"] == "BA")
    assert number(page, "Orders") == f"{s['orders']:,}"
    assert number(page, "Late") == f"{100 * s['late']:.1f}%"
    page.locator("#reset").click()


def test_seller_search_flag_and_detail(page):
    show(page, "sellers")
    page.locator("#sf").check()
    assert set(page.locator("#stable tbody tr td:last-child").all_inner_texts()) == {"Yes"}
    page.locator("#stable tbody button").first.click()
    assert page.locator("#sline svg").is_visible()
    page.locator("#sq").fill("zzz")
    assert "No seller matches" in page.locator("#stable").inner_text()
    page.locator("#sq").fill("")
    page.locator("#sf").uncheck()


@pytest.mark.parametrize("change", [{}, {"orders_per_month": 20000, "implementation_cost": 5000}, {"policy_late": 0.12}, {"adoption": 0}, {"conversion_gain_per_month": -4000}, {"total_cost_override": 90.0}, {"implementation_cost": 0, "running_cost_per_month": 0}])
def test_simulator_uses_the_python_formulas(page, change):
    x = {**DEFAULTS, "baseline_late": 0.0718, "policy_late": 0.0476, **change}
    for effect, cost in ((1, 1), (0.5, 0.7), (1.2, 1.3)):
        got = page.evaluate("([x, e, c]) => scenario(x, e, c)", [x, effect, cost])
        want = scenario(x, effect, cost)
        for k, v in want.items():
            assert got[k] == (None if v is None else pytest.approx(v)), k


def test_simulator_form(page):
    show(page, "simulator")
    page.locator("#i_policy_late").fill("12")
    assert "Never" in page.locator("#simout").inner_text()
    page.locator("#i_total").check()
    assert page.locator("#i_support_cost").is_disabled()
    page.locator("#simreset").click()
    assert page.locator("#i_support_cost").is_enabled()


def test_tabs_work_with_the_keyboard(page):
    show(page, "story")
    page.locator('nav [data-go="story"]').press("ArrowRight")
    assert page.locator('[data-view="explore"]').is_visible()
