"""Shared Playwright helpers for the browser-based scrapers.

These sites (Zillow / Apartments.com / Trulia) actively fight automated access:
bot detection, CAPTCHAs, and JS-rendered data. This module gives each scraper a
reasonably "human" browser context. Run these from your own machine/residential
IP for the best chance of success, and keep volumes polite. Respect each site's
Terms of Service.
"""
import sys
import time
from contextlib import contextmanager
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import REQUEST_DELAY_SECONDS, USER_AGENT

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:  # pragma: no cover
    PLAYWRIGHT_AVAILABLE = False


@contextmanager
def browser_page(headless: bool = True):
    """Yield a Playwright page with light anti-detection hardening."""
    if not PLAYWRIGHT_AVAILABLE:
        raise RuntimeError(
            "Playwright not installed. Run:\n"
            "    pip install playwright && playwright install chromium")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            args=["--disable-blink-features=AutomationControlled",
                  "--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1440, "height": 900},
            locale="en-US",
            timezone_id="America/Los_Angeles",
        )
        # Hide the most obvious automation signal.
        context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
        page = context.new_page()
        try:
            yield page
        finally:
            context.close()
            browser.close()


def polite_sleep(multiplier: float = 1.0):
    time.sleep(REQUEST_DELAY_SECONDS * multiplier)


def looks_blocked(html: str) -> bool:
    """Heuristic for CAPTCHA / bot walls."""
    if not html:
        return True
    markers = ["captcha", "are you a human", "px-captcha", "access to this page has been denied",
               "unusual traffic", "verify you are a human", "perimeterx", "/_Incapsula_"]
    low = html.lower()
    return any(m in low for m in markers)
