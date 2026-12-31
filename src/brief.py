"""python src/brief.py  ->  docs/executive-brief.pdf (two pages). Numbers and charts come from the finished page and results/."""

import os

from playwright.sync_api import sync_playwright

from build import facts, fill
from db import ROOT


def main() -> None:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = b.new_page(viewport={"width": 760, "height": 900})
        page.goto((ROOT / "site/index.html").as_uri())
        svg = {i: page.locator(f"#{i} svg").evaluate("e => e.outerHTML") for i in ("rules", "bymonth")}
        page.locator('nav [data-go="simulator"]').click()
        svg["heat"] = page.locator("#heat svg").evaluate("e => e.outerHTML")
        font = (ROOT / "site/index.html").read_text().split("@font-face{", 1)[1].split("}", 1)[0]
        html = (ROOT / "templates/brief.html").read_text().replace("/*FONT*/", "@font-face{" + font + "}")
        for k, v in svg.items():
            html = html.replace(f"<!--{k}-->", v)
        page.set_content(fill(html, facts()))
        page.evaluate("document.fonts.ready")
        page.pdf(path=str(ROOT / "docs/executive-brief.pdf"), format="Letter", print_background=True, margin={"top": "0.6in", "bottom": "0.55in", "left": "0.7in", "right": "0.7in"})
        b.close()


if __name__ == "__main__":
    main()
