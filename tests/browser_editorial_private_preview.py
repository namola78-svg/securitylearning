"""Offline Chromium UX smoke test for a private, verified navigation HTML.

Usage (Windows, outside the repository):
  python -m pip install playwright
  python -m playwright install chromium
  python tests/browser_editorial_private_preview.py --html "$env:TEMP\\SL-PR148-Verified-20261029-151854.html"

No server, upload, RDF revalidation, or publication is performed.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

def check(condition, message):
    if not condition:
        raise AssertionError(message)

def run(path: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("NOT_RUN / PLAYWRIGHT_NOT_INSTALLED") from exc

    check(path.is_file() and path.suffix.lower() == ".html", "LOCAL_HTML_REQUIRED")
    uri = path.resolve().as_uri()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width, height in ((1280, 900), (375, 812), (320, 640)):
                context = browser.new_context(viewport={"width": width, "height": height},
                                              java_script_enabled=False,
                                              service_workers="block")
                page = context.new_page()
                external = []
                def block_network(route):
                    if not route.request.url.startswith("file:"):
                        external.append(route.request.url)
                        route.abort()
                    else:
                        route.continue_()
                context.route("**/*", block_network)
                page.on("request", lambda request: external.append(request.url)
                        if not request.url.startswith("file:") else None)
                response = page.goto(uri, wait_until="load")
                check(page.url.startswith("file:"), "NOT_FILE_URL")
                check(page.locator("html").get_attribute("lang") == "ko", "MISSING_KOREAN_LANG")
                check(page.locator("main").count() == 1, "MAIN_LANDMARK")
                check(page.locator("nav[aria-label]").count() >= 1, "NAV_LANDMARK")
                check(page.locator("h1").count() == 1, "HEADING_STRUCTURE")
                check(page.get_by_text("PUBLICATION HOLD", exact=False).count() > 0, "HOLD_NOTICE")
                check(page.locator("meta[http-equiv='Content-Security-Policy']").count() == 1,
                      "MISSING_CSP")
                check(page.locator("script, iframe, object, embed, form").count() == 0,
                      "UNEXPECTED_ACTIVE_CONTENT")
                anchors = page.locator("a[href^='#']")
                check(anchors.count() >= 4, "NAVIGATION_LINKS")
                for index in range(anchors.count()):
                    href = anchors.nth(index).get_attribute("href")
                    target = href[1:]
                    check(bool(target) and page.locator("[id]").evaluate_all(
                        "(nodes, id) => nodes.filter(n => n.id === id).length", target) == 1,
                        "MISSING_OR_DUPLICATED_ANCHOR:" + href)
                for target in ("concepts", "objectives", "questions", "materials"):
                    nav = page.locator('nav a[href="#' + target + '"]')
                    check(nav.count() == 1, "MISSING_NAV:" + target)
                    nav.click()
                    check(page.url.endswith("#" + target), "NAV_HASH:" + target)
                summary = page.locator("article details > summary").first
                check(summary.count() == 1, "MISSING_DETAILS")
                details = page.locator("article details").first
                check(not details.evaluate("(el) => el.open"), "DETAILS_INITIAL_STATE")
                summary.focus()
                check(summary.evaluate("(el) => document.activeElement === el"),
                      "KEYBOARD_FOCUS")
                summary.press("Enter")
                check(details.evaluate("(el) => el.open"), "KEYBOARD_ENTER_OPEN")
                summary.press("Enter")
                check(not details.evaluate("(el) => el.open"), "KEYBOARD_ENTER_CLOSE")
                summary.press(" ")
                check(details.evaluate("(el) => el.open"), "KEYBOARD_SPACE_OPEN")
                if width <= 375:
                    check(page.evaluate(
                        "() => document.documentElement.scrollWidth <= window.innerWidth + 1"),
                        "HORIZONTAL_OVERFLOW:" + str(width))
                check(not external, "EXTERNAL_REQUEST_ATTEMPT:" + repr(external))
                print("PASS_SCOPED file:// width=" + str(width) +
                      " anchors=" + str(anchors.count()) + " keyboard/details/network")
                context.close()
        finally:
            browser.close()

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, required=True,
                        help="Existing private HTML on the same computer; never uploaded")
    args = parser.parse_args()
    try:
        run(args.html)
    except Exception as exc:
        print(type(exc).__name__ + ": " + str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
