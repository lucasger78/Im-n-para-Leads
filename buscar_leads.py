import json
import time
import csv
import os
from playwright.sync_api import sync_playwright

# 5 Búsquedas en Córdoba Capital
BUSQUEDAS = [
    {
        "rubro": "Mueblerías",
        "query": "mueblerias en cordoba",
        "lat": "-31.4602742",
        "lng": "-64.1905539",
        "zoom": "13z"
    },
    {
        "rubro": "Barberías",
        "query": "barberias en cordoba",
        "lat": "-31.4601146",
        "lng": "-64.1905539",
        "zoom": "13z"
    },
    {
        "rubro": "Bares y Restaurantes",
        "query": "bares y restaurantes en cordoba",
        "lat": "-31.459955",
        "lng": "-64.190554",
        "zoom": "13z"
    },
    {
        "rubro": "Panaderías",
        "query": "panaderias en cordoba",
        "lat": "-31.4597954",
        "lng": "-64.190554",
        "zoom": "13z"
    },
    {
        "rubro": "Metalúrgicas e Industriales",
        "query": "metalurgicas y maquinas industriales en cordoba",
        "lat": "-31.4596357",
        "lng": "-64.1905541",
        "zoom": "13z"
    }
]

def buscar_leads():
    leads_totales = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            locale="es-AR",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for b in BUSQUEDAS:
            rubro = b["rubro"]
            query = b["query"]
            url = f"https://www.google.com/maps/search/{query}/@{b['lat']},{b['lng']},{b['zoom']}"
            print(f"Buscando {rubro}: {url}")
            
            try:
                page.goto(url, timeout=60000)
                time.sleep(4)
                
                # Intentar saltar banner de cookies si aparece
                try:
                    cookie_btn = page.locator("button:has-text('Aceptar todo'), button:has-text('Accept all'), button:has-text('Aceptar')")
                    if cookie_btn.count() > 0:
                        cookie_btn.first.click()
                        time.sleep(2)
                except:
                    pass

                # Esperar a que cargue el feed
                feed_selector = 'div[role="feed"]'
                try:
                    page.wait_for_selector(feed_selector, timeout=10000)
                except:
                    print(f"No se encontró feed para {rubro}, intentando scroll general...")

                # Scroll en el feed para acumular al menos 10-12 fichas
                for _ in range(5):
                    try:
                        page.evaluate(f"""
                            const feed = document.querySelector('{feed_selector}');
                            if (feed) {{
                                feed.scrollBy(0, 1000);
                            }} else {{
                                window.scrollBy(0, 1000);
                            }}
                        """)
                        time.sleep(2)
                    except:
                        break

                # Obtener elementos de fichas
                # En Google Maps, las fichas suelen ser enlaces con aria-label o elementos dentro del feed
                fichas = page.locator('div[role="feed"] > div > a[href*="/maps/place/"]').all()
                if len(fichas) == 0:
                    # Alternativa de selector
                    fichas = page.locator('a[href*="/maps/place/"]').all()

                print(f"Fichas encontradas para {rubro}: {len(fichas)}")

                count = 0
                for ficha in fichas:
                    if count >= 10: # Extraer 10 por categoría para asegurar >=8 limpios
                        break
                    try:
                        # Extraer nombre del aria-label o texto
                        aria_label = ficha.get_attribute("aria-label")
                        if not aria_label:
                            continue
                        
                        nombre = aria_label.strip()
                        
                        # Hacer clic en la ficha para abrir panel de detalles
                        ficha.click()
                        time.sleep(3)

                        # Extraer detalles del panel izquierdo
                        # Dirección
                        direccion = ""
                        try:
                            dir_elem = page.locator('button[data-item-id="address"]')
                            if dir_elem.count() > 0:
                                direccion = dir_elem.first.inner_text().strip()
                        except:
                            pass

                        # Teléfono
                        telefono = ""
                        try:
                            tel_elem = page.locator('button[data-item-id^="phone:tel:"]')
                            if tel_elem.count() > 0:
                                telefono = tel_elem.first.inner_text().strip()
                        except:
                            pass

                        # Web
                        web = ""
                        try:
                            web_elem = page.locator('a[data-item-id="authority"]')
                            if web_elem.count() > 0:
                                web = web_elem.get_attribute("href").strip()
                        except:
                            pass

                        # Rating y Reseñas
                        rating = "0.0"
                        reseñas = "0"
                        try:
                            # Buscar elementos de rating ej: "4.5 estrellas 120 reseñas"
                            rating_elem = page.locator('div.F7nice > span:first-child')
                            if rating_elem.count() > 0:
                                rating = rating_elem.first.inner_text().strip().replace(',', '.')
                            
                            reviews_elem = page.locator('div.F7nice > span:last-child')
                            if reviews_elem.count() > 0:
                                reseñas_text = reviews_elem.first.inner_text().strip()
                                reseñas = ''.join(filter(str.isdigit, reseñas_text)) or "0"
                        except:
                            pass

                        # Categoría
                        categoria = rubro
                        try:
                            cat_elem = page.locator('button[jsaction*="pane.rating.category"]')
                            if cat_elem.count() > 0:
                                categoria = cat_elem.first.inner_text().strip()
                        except:
                            pass

                        # Evitar duplicados por nombre
                        if not any(l["nombre"] == nombre for l in leads_totales):
                            leads_totales.append({
                                "nombre": nombre,
                                "rubro": rubro,
                                "categoria": categoria,
                                "rating": rating,
                                "reseñas": reseñas,
                                "direccion": direccion if direccion else "Córdoba Capital, Argentina",
                                "web": web,
                                "telefono": telefono
                            })
                            count += 1
                            print(f"  -> Extraído: {nombre} | Tel: {telefono} | Web: {web}")

                    except Exception as e:
                        print(f"Error procesando ficha: {e}")
                        continue

            except Exception as e:
                print(f"Error en búsqueda {rubro}: {e}")

        browser.close()

    # Guardar en JSON intermedio
    with open("/workspaces/Im-n-para-Leads/leads_raw.json", "w", encoding="utf-8") as f:
        json.dump(leads_totales, f, ensure_ascii=False, indent=4)
    print(f"Total leads crudos extraídos: {len(leads_totales)}")

if __name__ == "__main__":
    buscar_leads()
