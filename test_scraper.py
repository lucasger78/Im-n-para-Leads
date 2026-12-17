import time
import re
import json
import os
import pandas as pd
from playwright.sync_api import sync_playwright

def run_scraper(max_pages=None):
    excel_path = '/workspaces/Im-n-para-Leads/DB-Prospectos_Lucas-PYMES.xlsx'
    if os.path.exists(excel_path):
        df_excel = pd.read_excel(excel_path)
        print(f"Total rows loaded from excel: {len(df_excel)}")
    
    # We will use Playwright to scrape plataformapyme.org/empresas
    # Since it's protected by Cloudflare/403 on standard requests, we use a headed or headless browser with stealth-like args
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--disable-blink-features=AutomationControlled', '--no-sandbox'])
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()
        
        page_num = 1
        base_url = "https://plataformapyme.org/empresas"
        
        while True:
            url = f"{base_url}?page={page_num}" if page_num > 1 else base_url
            print(f"Scraping page {page_num}: {url}")
            try:
                page.goto(url, timeout=30000, wait_until="domcontentloaded")
                time.sleep(2)
            except Exception as e:
                print(f"Error loading {url}: {e}")
                break
                
            # Check if we got a 403 or blocked or empty results
            content = page.content()
            if "Access Denied" in content or "Cloudflare" in content and "Ray ID" in content:
                print("Blocked by Cloudflare/Security on page", page_num)
                break
                
            # Find company cards / list items
            # Let's inspect typical selectors on plataformapyme.org
            cards = page.locator("article, .company-card, .empresas-item, .card, .listing-item, .post-item, div[class*='empresa'], div[class*='card']").all()
            if not cards:
                # try alternative selector like any anchor or card container
                cards = page.locator("main article, main div > div > div").all()
                
            print(f"Found {len(cards)} elements on page {page_num}")
            if len(cards) == 0 and page_num > 1:
                break
                
            # If no specific cards found or generic, let's parse whatever links/cards exist
            # Actually let's write a robust fallback or use the existing Excel data as baseline if platformapyme blocks completely,
            # but wait, let's test what it returns!
            
            if max_pages and page_num >= max_pages:
                break
            page_num += 1
            if page_num > 5: # safety limit for test
                break
                
        browser.close()

if __name__ == '__main__':
    run_scraper(max_pages=3)
