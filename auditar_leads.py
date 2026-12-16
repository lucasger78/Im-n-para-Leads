#!/usr/bin/env python3
"""Audit website, SEO, GEO schema, and social media presence of scraped leads.

Reads `leads_raw.csv`, visits each lead's website (if present) via `requests`,
performs HTML parsing with `BeautifulSoup4`, and generates a detailed audit
report saved as `leads_audit.csv`.
"""

import csv
import sys
from pathlib import Path
from typing import Dict, Any
import requests
from bs4 import BeautifulSoup

INPUT_CSV = Path("leads_raw.csv")
OUTPUT_CSV = Path("leads_audit.csv")


def audit_website(url: str) -> Dict[str, Any]:
    audit = {
        "web_estado": "Sin Web",
        "web_edad": "Desconocida",
        "seo_title": False,
        "seo_description": False,
        "geo_schema": False,
        "redes_sociales": [],
    }
    if not url or not url.startswith("http"):
        # try prepending https
        if url:
            url = "https://" + url
        else:
            return audit

    try:
        response = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if response.status_code == 200:
            audit["web_estado"] = "Activa"
            soup = BeautifulSoup(response.text, "html.parser")

            # SEO Title
            if soup.find("title") and soup.find("title").text.strip():
                audit["seo_title"] = True

            # SEO Description
            meta_desc = soup.find("meta", attrs={"name": lambda x: x and x.lower() == "description"})
            if meta_desc and meta_desc.get("content"):
                audit["seo_description"] = True

            # GEO Schema (LD-JSON with Place/LocalBusiness)
            schemas = soup.find_all("script", type="application/ld+json")
            for s in schemas:
                text = s.string or ""
                if "LocalBusiness" in text or "Place" in text or "GeoCoordinates" in text:
                    audit["geo_schema"] = True
                    break

            # Social media detection
            text_lower = response.text.lower()
            socials = []
            if "instagram.com" in text_lower:
                socials.append("Instagram")
            if "facebook.com" in text_lower:
                socials.append("Facebook")
            if "wa.me" in text_lower or "whatsapp" in text_lower:
                socials.append("WhatsApp")
            audit["redes_sociales"] = ", ".join(socials) if socials else "Ninguna"

            # Web age/modernity approximation via modern tech markers
            if soup.find("script", src=lambda x: x and ("react" in x or "vue" in x or "next" in x)) or soup.find(id="__next"):
                audit["web_edad"] = "Moderna"
            else:
                audit["web_edad"] = "Tradicional/Básica"
        else:
            audit["web_estado"] = f"Error {response.status_code}"
    except requests.exceptions.RequestException:
        audit["web_estado"] = "Inaccesible"

    return audit


def main() -> None:
    if not INPUT_CSV.exists():
        print(f"Error: {INPUT_CSV} not found.", file=sys.stderr)
        sys.exit(1)

    audited_rows = []
    with INPUT_CSV.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        for row in reader:
            website = row.get("website", "")
            audit = audit_website(website)
            row.update({
                "web_estado": audit["web_estado"],
                "web_edad": audit["web_edad"],
                "seo_title": str(audit["seo_title"]),
                "seo_description": str(audit["seo_description"]),
                "geo_schema": str(audit["geo_schema"]),
                "redes_sociales": audit["redes_sociales"],
            })
            audited_rows.append(row)

    new_fields = [
        "nombre", "rubro", "rating", "reviews", "direccion", "website", "telefono",
        "web_estado", "web_edad", "seo_title", "seo_description", "geo_schema", "redes_sociales"
    ]
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=new_fields)
        writer.writeheader()
        writer.writerows(audited_rows)

    print(f"Audit completed. Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
