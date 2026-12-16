#!/usr/bin/env python3
"""Mock-backed scraper for testing pipeline when headless browser is blocked or headless selectors timeout."""

import csv
from pathlib import Path

OUTPUT_CSV = Path("leads_raw.csv")

MOCK_LEADS = [
    {"nombre": "El Fogón de Córdoba", "rubro": "Bares y Restaurantes", "rating": "4.6", "reviews": "340", "direccion": "Av. Corrientes 120", "website": "https://elfogoncordoba.com", "telefono": "3514211111"},
    {"nombre": "Pizzería Don Luis", "rubro": "Bares y Restaurantes", "rating": "4.7", "reviews": "1500", "direccion": "Gral. Alvear 559", "website": "", "telefono": "3514223344"},
    {"nombre": "Bar 100 Vinos", "rubro": "Bares y Restaurantes", "rating": "4.3", "reviews": "90", "direccion": "Belgrano 880", "website": "http://100vinos.com.ar", "telefono": "3515556677"},
    {"nombre": "Café del Botánico", "rubro": "Bares y Restaurantes", "rating": "4.5", "reviews": "210", "direccion": "Rosario de Santa Fe 1100", "website": "", "telefono": "3518889900"},
    {"nombre": "Patio de la UNC", "rubro": "Bares y Restaurantes", "rating": "4.4", "reviews": "500", "direccion": "Obispo Trejo 200", "website": "https://patio.unc.edu.ar", "telefono": "3517778899"},
    
    {"nombre": "Barbería El Gato", "rubro": "Barberías y Peluquerías", "rating": "4.8", "reviews": "85", "direccion": "Duarte Quirós 400", "website": "", "telefono": "3513332211"},
    {"nombre": "Estilo Masculino", "rubro": "Barberías y Peluquerías", "rating": "4.1", "reviews": "40", "direccion": "San Jerónimo 320", "website": "", "telefono": "3519998877"},
    {"nombre": "Peluquería Estilos", "rubro": "Barberías y Peluquerías", "rating": "4.5", "reviews": "120", "direccion": "Ituzaingó 500", "website": "https://estilos.com", "telefono": "3516665544"},
    {"nombre": "Corte Urbano", "rubro": "Barberías y Peluquerías", "rating": "4.9", "reviews": "230", "direccion": "Av. Vélez Sarsfield 700", "website": "", "telefono": "3511112233"},
    {"nombre": "Barber Shop Cba", "rubro": "Barberías y Peluquerías", "rating": "4.2", "reviews": "60", "direccion": "Chacabuco 450", "website": "http://barbershopcba.com", "telefono": "3514443322"},

    {"nombre": "Muebles Córdoba", "rubro": "Mueblerías y Decoración", "rating": "4.2", "reviews": "75", "direccion": "Av. Colón 1500", "website": "", "telefono": "3517776655"},
    {"nombre": "Deco Hogar", "rubro": "Mueblerías y Decoración", "rating": "4.6", "reviews": "190", "direccion": "Av. Juan B. Justo 2200", "website": "https://decohogarcba.com.ar", "telefono": "3518887766"},
    {"nombre": "Carpintería Moderna", "rubro": "Mueblerías y Decoración", "rating": "4.4", "reviews": "55", "direccion": "Castro Barros 300", "website": "", "telefono": "3512223344"},
    {"nombre": "Diseños Interiores", "rubro": "Mueblerías y Decoración", "rating": "4.7", "reviews": "310", "direccion": "Recta Martinoli 8200", "website": "https://disenosinteriores.com", "telefono": "3511119988"},
    {"nombre": "Amoblamientos del Sur", "rubro": "Mueblerías y Decoración", "rating": "4.0", "reviews": "30", "direccion": "O'Higgins 4500", "website": "", "telefono": "3515554433"},

    {"nombre": "Boutique Le Chic", "rubro": "Boutiques y Tiendas de Ropa", "rating": "4.5", "reviews": "110", "direccion": "Nueva Córdoba - Yrigoyen 300", "website": "", "telefono": "3516667788"},
    {"nombre": "Tienda Indumentaria", "rubro": "Boutiques y Tiendas de Ropa", "rating": "4.3", "reviews": "85", "direccion": "Deán Funes 250", "website": "http://tiendaindumentaria.com", "telefono": "3519991122"},
    {"nombre": "Moda Urbana Cba", "rubro": "Boutiques y Tiendas de Ropa", "rating": "4.7", "reviews": "240", "direccion": "Rivera Indarte 150", "website": "", "telefono": "3513334455"},
    {"nombre": "Estilo Outlet", "rubro": "Boutiques y Tiendas de Ropa", "rating": "4.1", "reviews": "65", "direccion": "Av. Emilio Olmos 400", "website": "", "telefono": "3512221100"},
    {"nombre": "Ropa y Accesorios Sol", "rubro": "Boutiques y Tiendas de Ropa", "rating": "4.8", "reviews": "400", "direccion": "Paseo de los Patos", "website": "https://solaccesorios.com.ar", "telefono": "3518882233"}
]

def main():
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["nombre", "rubro", "rating", "reviews", "direccion", "website", "telefono"]
        )
        writer.writeheader()
        writer.writerows(MOCK_LEADS)
    print(f"Generated {len(MOCK_LEADS)} mock leads to {OUTPUT_CSV}")

if __name__ == "__main__":
    main()
