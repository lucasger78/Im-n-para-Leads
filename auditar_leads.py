import json
import requests
from bs4 import BeautifulSoup
import re

def auditar_leads():
    with open("/workspaces/Im-n-para-Leads/leads_raw.json", "r", encoding="utf-8") as f:
        leads = json.load(f)

    audados = []
    for lead in leads:
        web = lead["web"]
        auditoria = {
            "tiene_web": bool(web and web.startswith("http")),
            "https": False,
            "viewport_movil": False,
            "seo_title": False,
            "seo_description": False,
            "h1": False,
            "geo_schema": False,
            "redes": {
                "instagram": False,
                "facebook": False,
                "linkedin": False,
                "tiktok": False
            }
        }

        if auditoria["tiene_web"]:
            try:
                if web.startswith("https://"):
                    auditoria["https"] = True
                
                headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                resp = requests.get(web, headers=headers, timeout=8)
                html = resp.text
                soup = BeautifulSoup(html, "html.parser")

                # Viewport móvil
                viewport = soup.find("meta", attrs={"name": "viewport"})
                if viewport and "width=device-width" in viewport.get("content", "").lower():
                    auditoria["viewport_movil"] = True

                # SEO Title
                if soup.find("title") and len(soup.find("title").text.strip()) > 5:
                    auditoria["seo_title"] = True

                # SEO Description
                desc = soup.find("meta", attrs={"name": "description"})
                if desc and len(desc.get("content", "").strip()) > 10:
                    auditoria["seo_description"] = True

                # H1
                if soup.find("h1"):
                    auditoria["h1"] = True

                # GEO Schema.org JSON-LD
                scripts = soup.find_all("script", type="application/ld+json")
                for s in scripts:
                    content = s.string or s.text
                    if content and ("GeoCoordinates" in content or "LocalBusiness" in content or "address" in content or "geo" in content):
                        auditoria["geo_schema"] = True
                        break

                # Redes sociales en la web
                all_links = [a.get("href", "").lower() for a in soup.find_all("a", href=True)]
                for link in all_links:
                    if "instagram.com" in link:
                        auditoria["redes"]["instagram"] = True
                    if "facebook.com" in link or "fb.com" in link:
                        auditoria["redes"]["facebook"] = True
                    if "linkedin.com" in link:
                        auditoria["redes"]["linkedin"] = True
                    if "tiktok.com" in link:
                        auditoria["redes"]["tiktok"] = True

            except Exception as e:
                print(f"Error auditando web {web}: {e}")

        lead["auditoria"] = auditoria
        audados.append(lead)

    with open("/workspaces/Im-n-para-Leads/leads_auditados.json", "w", encoding="utf-8") as f:
        json.dump(audados, f, ensure_ascii=False, indent=4)
    print("Auditoría completada exitosamente.")

if __name__ == "__main__":
    auditar_leads()
