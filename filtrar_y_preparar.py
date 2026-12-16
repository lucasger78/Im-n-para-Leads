#!/usr/bin/env python3
"""Filter, clean, prioritize, and generate final outputs (CSV, Markdown, HTML).

Reads `leads_audit.csv`, deduplicates, standardizes phone numbers to Argentine format
(`549...`), prioritizes leads into ALTA and MEDIA, generates WhatsApp message templates
signed by Lucas Conti, and exports final reports: `leads_final.csv`, `informe_leads.md`,
and `panel_leads.html`.
"""

import csv
import re
import sys
from pathlib import Path
from typing import List, Dict, Any

INPUT_CSV = Path("leads_audit.csv")
OUTPUT_CSV = Path("leads_final.csv")
OUTPUT_MD = Path("informe_leads.md")
OUTPUT_HTML = Path("panel_leads.html")


def normalize_phone(phone: str) -> str:
    """Normalize phone number to international Argentine mobile format: 549..."""
    if not phone:
        return ""
    digits = re.sub(r"\D", "", phone)
    if not digits:
        return ""
    # If starts with 549..., keep
    if digits.startswith("549") and len(digits) >= 12:
        return digits
    # If starts with 54 but not 9, add 9 for mobile if needed or leave
    if digits.startswith("54") and not digits.startswith("549"):
        return "549" + digits[2:]
    # If local Córdoba mobile (starts with 9 or 351...)
    if digits.startswith("351") or digits.startswith("9351"):
        if not digits.startswith("9"):
            digits = "9" + digits
        return "54" + digits
    return "549" + digits


def prioritize_lead(row: Dict[str, str]) -> str:
    """Determine priority: ALTA if no website or inactive/no SEO, else MEDIA."""
    web_estado = row.get("web_estado", "")
    seo_title = row.get("seo_title") == "True"
    if web_estado in ["Sin Web", "Inaccesible", "Error 404"] or not seo_title:
        return "ALTA"
    return "MEDIA"


def generate_whatsapp_message(name: str, category: str) -> str:
    return (
        f"¡Hola {name}! Soy Lucas Conti. Estuve analizando la presencia digital de "
        f"su negocio en el rubro de {category} en Córdoba y note oportunidades "
        "para atraer muchos más clientes a través de Google y su sitio web. "
        "¿Tendrían 5 minutos esta semana para conversar?"
    )


def main() -> None:
    if not INPUT_CSV.exists():
        print(f"Error: {INPUT_CSV} not found.", file=sys.stderr)
        sys.exit(1)

    leads: List[Dict[str, Any]] = []
    seen = set()

    with INPUT_CSV.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("nombre", "").strip()
            address = row.get("direccion", "").strip()
            key = (name.lower(), address.lower())
            if key in seen or not name:
                continue
            seen.add(key)

            row["telefono"] = normalize_phone(row.get("telefono", ""))
            row["prioridad"] = prioritize_lead(row)
            row["whatsapp_msg"] = generate_whatsapp_message(name, row.get("rubro", ""))
            leads.append(row)

    # Sort: ALTA first
    leads.sort(key=lambda x: 0 if x["prioridad"] == "ALTA" else 1)

    fieldnames = [
        "nombre", "rubro", "prioridad", "rating", "reviews", "direccion",
        "website", "telefono", "web_estado", "web_edad", "seo_title",
        "seo_description", "geo_schema", "redes_sociales", "whatsapp_msg"
    ]

    # Write CSV
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(leads)

    # Write Markdown Report
    with OUTPUT_MD.open("w", encoding="utf-8") as f:
        f.write("# Informe de Leads - Córdoba Capital\n\n")
        f.write(f"Total de leads procesados y priorizados: **{len(leads)}**\n\n")
        f.write("## Resumen por Prioridad\n")
        alta_count = sum(1 for l in leads if l["prioridad"] == "ALTA")
        media_count = sum(1 for l in leads if l["prioridad"] == "MEDIA")
        f.write(f"- **ALTA**: {alta_count}\n")
        f.write(f"- **MEDIA**: {media_count}\n\n")
        f.write("## Listado Detallado\n\n")
        for l in leads:
            f.write(f"### {l['nombre']} ({l['rubro']})\n")
            f.write(f"- **Prioridad**: {l['prioridad']}\n")
            f.write(f"- **Rating**: {l['rating']} ({l['reviews']} reseñas)\n")
            f.write(f"- **Dirección**: {l['direccion']}\n")
            f.write(f"- **Web**: {l['website']} (Estado: {l['web_estado']})\n")
            f.write(f"- **Teléfono**: {l['telefono']}\n")
            f.write(f"- **Mensaje WA**: _{l['whatsapp_msg']}_\n\n")

    # Write Editable & Downloadable HTML Panel
    html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Panel de Leads - Córdoba Capital</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f4f7f6; color: #333; }}
        h1 {{ color: #2c3e50; }}
        .controls {{ margin-bottom: 20px; }}
        button {{ padding: 10px 15px; background: #3498db; color: white; border: none; cursor: pointer; border-radius: 4px; }}
        button:hover {{ background: #2980b9; }}
        table {{ width: 100%; border-collapse: collapse; background: white; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        th, td {{ padding: 12px; border: 1px solid #ddd; text-align: left; font-size: 14px; }}
        th {{ background: #2c3e50; color: white; }}
        tr:nth-child(even) {{ background: #f9f9f9; }}
        [contenteditable="true"] {{ background: #fffdf0; border: 1px dashed #f39c12; }}
        .alta {{ color: #c0392b; font-weight: bold; }}
        .media {{ color: #d35400; font-weight: bold; }}
    </style>
</head>
<body>
    <h1>Panel Comercial de Leads - Córdoba Capital</h1>
    <div class="controls">
        <button onclick="downloadCSV()">Descargar CSV Actualizado</button>
        <span style="margin-left: 15px; font-style: italic; color: #666;">* Las celdas de la tabla son editables directamente haciendo clic sobre ellas.</span>
    </div>
    <table id="leadsTable">
        <thead>
            <tr>
                <th>Nombre</th>
                <th>Rubro</th>
                <th>Prioridad</th>
                <th>Rating</th>
                <th>Dirección</th>
                <th>Website</th>
                <th>Teléfono</th>
                <th>Estado Web</th>
                <th>Mensaje WhatsApp</th>
            </tr>
        </thead>
        <tbody>
"""
    for l in leads:
        p_class = "alta" if l["prioridad"] == "ALTA" else "media"
        html_content += f"""            <tr>
                <td contenteditable="true">{l['nombre']}</td>
                <td contenteditable="true">{l['rubro']}</td>
                <td contenteditable="true" class="{p_class}">{l['prioridad']}</td>
                <td contenteditable="true">{l['rating']}</td>
                <td contenteditable="true">{l['direccion']}</td>
                <td contenteditable="true">{l['website']}</td>
                <td contenteditable="true">{l['telefono']}</td>
                <td contenteditable="true">{l['web_estado']}</td>
                <td contenteditable="true">{l['whatsapp_msg']}</td>
            </tr>
"""

    html_content += """        </tbody>
    </table>

    <script>
        function downloadCSV() {
            const rows = document.querySelectorAll("#leadsTable tr");
            let csvContent = "";
            rows.forEach(row => {
                const cols = row.querySelectorAll("th, td");
                const data = Array.from(cols).map(c => `"${c.innerText.replace(/"/g, '""')}"`);
                csvContent += data.join(",") + "\\n";
            });
            const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'leads_final_editado.csv';
            a.click();
        }
    </script>
</body>
</html>
"""
    OUTPUT_HTML.write_text(html_content, encoding="utf-8")
    print(f"Filtering and report generation completed. Outputs: {OUTPUT_CSV}, {OUTPUT_MD}, {OUTPUT_HTML}")


if __name__ == "__main__":
    main()
