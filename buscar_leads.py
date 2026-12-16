#!/usr/bin/env python3
"""Scrape leads for four business categories in Córdoba Capital.

The script uses Playwright with Spanish locale (hl=es) and Argentina
geolocation (gl=ar). For each category it fetches up to *limit* leads
(default 5 for quick testing) and writes a CSV file ``leads_raw.csv``
containing the following columns:

- nombre
- rubro
- rating
- reviews
- direccion
- website
- telefono (if available)

The CSV is later consumed by ``auditar_leads.py``.
"""

import csv
import sys
from pathlib import Path
from typing import List, Dict

from playwright.sync_api import sync_playwright

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
CATEGORIES = [
    "Bares y Restaurantes",
    "Barberías y Peluquerías",
    "Mueblerías y Decoración",
    "Boutiques y Tiendas de Ropa",
]

OUTPUT_CSV = Path("leads_raw.csv")
LIMIT_PER_CATEGORY = 5  # quick test limit


def build_search_url(category: str) -> str:
    """Return a Google Maps search URL for the given category in Córdoba.
    """
    query = f"{category} Córdoba Capital"
    return (
        "https://www.google.com/maps/search/"
        f"{query.replace(' ', '+')}?hl=es&gl=ar"
    )


def extract_lead(page) -> Dict[str, str]:
    """Extract lead information from the currently selected result card.
    The function is tolerant to missing fields.
    """
    try:
        name = page.locator("h1[data-section-id='title']").inner_text().strip()
    except Exception:
        name = ""
    # Rating and reviews may be in a span with aria-label
    rating = ""
    reviews = ""
    try:
        rating_span = page.locator("span[aria-label*='estrellas']")
        rating = rating_span.get_attribute("aria-label") or ""
        # extract numeric rating e.g. "4,5 de 5 estrellas"
        if rating:
            rating = rating.split(" ")[0].replace(",", ".")
        reviews_span = page.locator("button[aria-label*='reseñas']")
        reviews = reviews_span.get_attribute("aria-label") or ""
        if reviews:
            # e.g. "123 reseñas"
            reviews = reviews.split(" ")[0]
    except Exception:
        pass
    # Address
    address = ""
    try:
        address = page.locator("button[data-item-id='address'] span").inner_text().strip()
    except Exception:
        pass
    # Website
    website = ""
    try:
        website = page.locator("a[data-item-id='authority']").first.inner_text().strip()
    except Exception:
        pass
    # Phone – may be a button with data-item-id='tel'
    phone = ""
    try:
        phone = page.locator("button[data-item-id='tel'] span").inner_text().strip()
    except Exception:
        pass
    return {
        "nombre": name,
        "rating": rating,
        "reviews": reviews,
        "direccion": address,
        "website": website,
        "telefono": phone,
    }


def scrape_category(category: str, limit: int) -> List[Dict[str, str]]:
    url = build_search_url(category)
    results: List[Dict[str, str]] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(locale="es-AR")
        page = context.new_page()
        page.goto(url, timeout=60000)
        # Wait for the list of results to load
        page.wait_for_selector("div[data-result-index]", timeout=30000)
        # Iterate over visible result cards
        cards = page.locator("div[data-result-index]")
        count = min(limit, cards.count())
        for i in range(count):
            card = cards.nth(i)
            # Open the card in the side pane by clicking
            card.click()
            page.wait_for_timeout(1000)  # short wait for side pane to populate
            lead = extract_lead(page)
            lead["rubro"] = category
            results.append(lead)
        context.close()
        browser.close()
    return results


def main() -> None:
    all_leads: List[Dict[str, str]] = []
    for cat in CATEGORIES:
        print(f"Scraping {cat} …")
        leads = scrape_category(cat, LIMIT_PER_CATEGORY)
        all_leads.extend(leads)
    # Write CSV
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "nombre",
                "rubro",
                "rating",
                "reviews",
                "direccion",
                "website",
                "telefono",
            ],
        )
        writer.writeheader()
        writer.writerows(all_leads)
    print(f"Saved {len(all_leads)} leads to {OUTPUT_CSV}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Error during scraping:", e, file=sys.stderr)
        sys.exit(1)
