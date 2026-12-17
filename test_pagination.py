import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    try:
        page.goto("https://plataformapyme.org/empresas", timeout=60000, wait_until="domcontentloaded")
        time.sleep(3)
        print("Título:", page.title())
        content = page.content()
        print("Longitud HTML:", len(content))
        pagination_links = page.locator("a.page-link, .pagination a, nav a").all_inner_texts()
        print("Links de paginación encontrados:", pagination_links)
    except Exception as e:
        print("Error:", e)
    browser.close()
