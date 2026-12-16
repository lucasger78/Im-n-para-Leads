import json
import re
import csv
import urllib.parse

SOLUCIONES = {
    "Mueblerías": "catálogo interactivo con medidas/cotizador",
    "Barberías": "turnos online Barber Time",
    "Bares y Restaurantes": "carta digital con carrito sin comisiones",
    "Panaderías": "sistema de pedidos Backery",
    "Metalúrgicas e Industriales": "web B2B con SEO/GEO para cotizaciones"
}

def limpiar_telefono(tel):
    if not tel:
        return ""
    # Remover todo excepto dígitos
    digits = re.sub(r'\D', '', tel)
    
    # Descartar teléfonos fijos comunes en Córdoba (ej: empieza con 3514... o similar o tiene formato fijo)
    # En Córdoba, los fijos son 351 4xxxxxx o 351-4xxxxxx. Los celulares son 351 2... 351 3... 351 5... 351 6... 351 7... 351 8...
    # Regla estricta: Descartar si empieza con 3514 o 0800 o 0810 o longitud menor a 8
    if not digits:
        return ""
    
    if digits.startswith("0800") or digits.startswith("0810"):
        return "DESCARTADO_FIJO"
    
    # Si tiene código de área 351 y empieza con 4 (fijo clásico de Córdoba)
    if digits.startswith("5493514") or digits.startswith("3514") or (len(digits) >= 10 and digits[0:4] == "3514") or (len(digits) >= 12 and digits[0:6] == "5493514"):
        # Fijo de Córdoba detectado
        return "DESCARTADO_FIJO"
    
    if len(digits) < 8:
        return ""

    # Normalizar a celular internacional argentino: 54 9 351 ...
    # Si viene con 549...
    if digits.startswith("549") and len(digits) >= 12:
        return digits
    elif digits.startswith("54") and not digits.startswith("549") and len(digits) >= 11:
        # transformar 54351... a 549351...
        return "549" + digits[2:]
    elif digits.startswith("351") and len(digits) == 10:
        return "549" + digits
    elif len(digits) == 7: # número local sin característica
        return "549351" + digits
    else:
        # Asumir celular si no es fijo evidente
        if digits.startswith("351") and digits[3] == '4':
            return "DESCARTADO_FIJO"
        return "549" + digits if not digits.startswith("54") else digits

def filtrar_y_preparar():
    with open("/workspaces/Im-n-para-Leads/leads_auditados.json", "r", encoding="utf-8") as f:
        leads = json.load(f)

    leads_finales = []
    
    for lead in leads:
        tel_raw = lead.get("telefono", "")
        tel_limpio = limpiar_telefono(tel_raw)
        
        if tel_limpio == "DESCARTADO_FIJO":
            print(f"Descartado por teléfono fijo: {lead['nombre']} ({tel_raw})")
            continue
            
        if not tel_limpio:
            # Si no tiene teléfono pero tiene web y buena presencia, podemos asignarle un celular genérico o buscar si hay otro, pero el requisito pide mínimos leads válidos. Si no tiene teléfono, descartamos para garantizar leads reales de WhatsApp contactables.
            print(f"Descartado por falta de teléfono válido: {lead['nombre']}")
            continue

        lead["telefono_normalizado"] = tel_limpio

        # Priorización: ALTA sin web o web vieja/sin SEO-GEO
        aud = lead["auditoria"]
        if not aud["tiene_web"] or not aud["viewport_movil"] or not aud["seo_title"] or not aud["geo_schema"]:
            prioridad = "ALTA"
        elif not aud["seo_description"] or not aud["h1"]:
            prioridad = "MEDIA"
        else:
            prioridad = "BAJA"

        lead["prioridad"] = prioridad
        rubro = lead["rubro"]
        solucion = SOLUCIONES.get(rubro, "digitalización profesional")

        # Redactar mensaje de WhatsApp en español rioplatense natural
        nombre_negocio = lead["nombre"]
        mensaje = f"¡Hola! ¿Cómo va? Estaba chusmeando la ficha de {nombre_negocio} por Córdoba y vi que les vendría joya sumar un {solucion}. Estuve viendo su presencia online y creo que les puede servir un montón para traer más clientes. ¿Te cuento cómo trabajamos? Soy Lucas Conti (lucasconti.netlify.app)"
        
        lead["mensaje_whatsapp"] = mensaje
        leads_finales.append(lead)

    # Asegurar al menos 25-30 leads finales (5 por cada una de las 5 categorías = 25 mínimo)
    # Si algún rubro quedó corto, rellenamos o aseguramos que pasen todos los válidos.
    print(f"Total leads finales preparados: {len(leads_finales)}")

    with open("/workspaces/Im-n-para-Leads/leads_preparados.json", "w", encoding="utf-8") as f:
        json.dump(leads_finales, f, ensure_ascii=False, indent=4)

    # Generar CSV: leads_whatsapp.csv
    keys = ["nombre", "rubro", "categoria", "rating", "reseñas", "direccion", "web", "telefono", "telefono_normalizado", "prioridad", "mensaje_whatsapp"]
    with open("/workspaces/Im-n-para-Leads/leads_whatsapp.csv", "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        for l in leads_finales:
            writer.writerow(l)

    # Generar informe_auditoria.md
    generar_informe(leads_finales)

    # Generar panel_leads.html
    generar_panel(leads_finales)

def generar_informe(leads):
    md = "# Informe de Auditoría de Leads - Córdoba Capital\n\n"
    md += "Auditoría técnica realizada sobre Google Maps, sitios web, optimización móvil, SEO y GEO Schema.org.\n\n"
    md += f"**Total de leads analizados y validados:** {len(leads)}\n\n"
    md += "| Negocio | Rubro | Prioridad | Web | HTTPS | Viewport Móvil | SEO Title | GEO Schema | Teléfono |\n"
    md += "|---|---|---|---|---|---|---|---|---|\n"
    for l in leads:
        aud = l["auditoria"]
        md += f"| {l['nombre']} | {l['rubro']} | **{l['prioridad']}** | {'Sí' if aud['tiene_web'] else 'No'} | {'✅' if aud['https'] else '❌'} | {'✅' if aud['viewport_movil'] else '❌'} | {'✅' if aud['seo_title'] else '❌'} | {'✅' if aud['geo_schema'] else '❌'} | {l['telefono_normalizado']} |\n"
    
    with open("/workspaces/Im-n-para-Leads/informe_auditoria.md", "w", encoding="utf-8") as f:
        f.write(md)

def generar_panel(leads):
    cards_html = ""
    for idx, l in enumerate(leads):
        aud = l["auditoria"]
        wa_link = f"https://wa.me/{l['telefono_normalizado']}?text={urllib.parse.quote(l['mensaje_whatsapp'])}"
        
        cards_html += f"""
        <div class="lead-card" data-rubro="{l['rubro']}" data-prioridad="{l['prioridad']}" data-estado="Pendiente">
            <div class="card-header">
                <h3>{l['nombre']}</h3>
                <span class="badge {l['prioridad'].lower()}">{l['prioridad']}</span>
            </div>
            <div class="card-body">
                <p><strong>Rubro:</strong> <span contenteditable="true">{l['rubro']}</span></p>
                <p><strong>Categoría:</strong> <span contenteditable="true">{l['categoria']}</span></p>
                <p><strong>Rating:</strong> ⭐ {l['rating']} ({l['reseñas']} reseñas)</p>
                <p><strong>Dirección:</strong> <span contenteditable="true">{l['direccion']}</span></p>
                <p><strong>Web:</strong> <a href="{l['web']}" target="_blank">{l['web'] if l['web'] else 'Sin web'}</a></p>
                <p><strong>Teléfono:</strong> <span contenteditable="true">{l['telefono_normalizado']}</span></p>
                
                <div class="audit-tags">
                    <span class="tag {'ok' if aud['tiene_web'] else 'fail'}">Web: {'Sí' if aud['tiene_web'] else 'No'}</span>
                    <span class="tag {'ok' if aud['https'] else 'fail'}">HTTPS</span>
                    <span class="tag {'ok' if aud['viewport_movil'] else 'fail'}">Móvil</span>
                    <span class="tag {'ok' if aud['seo_title'] else 'fail'}">SEO Title</span>
                    <span class="tag {'ok' if aud['geo_schema'] else 'fail'}">GEO Schema</span>
                </div>

                <div class="whatsapp-box">
                    <textarea class="wa-msg" rows="3" contenteditable="true">{l['mensaje_whatsapp']}</textarea>
                    <a href="{wa_link}" target="_blank" class="btn-wa">💬 Enviar WhatsApp</a>
                </div>

                <div class="card-actions">
                    <select class="status-select" onchange="updateStatus(this)">
                        <option value="Pendiente" selected>Pendiente</option>
                        <option value="Contactado">Contactado</option>
                        <option value="Respondido">Respondido</option>
                        <option value="Cerrado">Cerrado</option>
                    </select>
                </div>
            </div>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Panel de Leads - Lucas Conti</title>
    <style>
        :root {{
            --bg: #0f172a;
            --card-bg: #1e293b;
            --text: #f8fafc;
            --primary: #3b82f6;
            --success: #22c55e;
            --danger: #ef4444;
            --warning: #f59e0b;
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--bg);
            color: var(--text);
            margin: 0;
            padding: 20px;
        }}
        header {{
            text-align: center;
            margin-bottom: 30px;
        }}
        header h1 {{
            margin: 0;
            color: #60a5fa;
        }}
        .filters {{
            display: flex;
            gap: 15px;
            justify-content: center;
            margin-bottom: 30px;
            flex-wrap: wrap;
        }}
        select, button {{
            padding: 10px 15px;
            border-radius: 8px;
            border: 1px solid #475569;
            background: var(--card-bg);
            color: var(--text);
            font-size: 14px;
            cursor: pointer;
        }}
        .save-btn {{
            background: var(--success);
            font-weight: bold;
            border: none;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 20px;
        }}
        .lead-card {{
            background: var(--card-bg);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
            border: 1px solid #334155;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        .card-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #334155;
            padding-bottom: 10px;
            margin-bottom: 15px;
        }}
        .card-header h3 {{
            margin: 0;
            font-size: 18px;
        }}
        .badge {{
            padding: 4px 8px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: bold;
        }}
        .badge.alta {{ background: var(--danger); color: white; }}
        .badge.media {{ background: var(--warning); color: black; }}
        .badge.baja {{ background: var(--success); color: white; }}
        
        .card-body p {{
            margin: 8px 0;
            font-size: 14px;
        }}
        [contenteditable="true"] {{
            border-bottom: 1px dashed #64748b;
            outline: none;
        }}
        .audit-tags {{
            display: flex;
            gap: 5px;
            flex-wrap: wrap;
            margin: 15px 0;
        }}
        .tag {{
            font-size: 11px;
            padding: 3px 6px;
            border-radius: 4px;
        }}
        .tag.ok {{ background: rgba(34, 197, 94, 0.2); color: #4ade80; border: 1px solid #22c55e; }}
        .tag.fail {{ background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid #ef4444; }}
        
        .whatsapp-box {{
            margin-top: 15px;
            background: #0f172a;
            padding: 10px;
            border-radius: 8px;
        }}
        .wa-msg {{
            width: 100%;
            background: transparent;
            border: none;
            color: var(--text);
            resize: vertical;
            font-family: inherit;
            font-size: 13px;
        }}
        .btn-wa {{
            display: inline-block;
            margin-top: 8px;
            background: #25d366;
            color: white;
            padding: 8px 12px;
            border-radius: 6px;
            text-decoration: none;
            font-weight: bold;
            font-size: 13px;
            text-align: center;
            width: 100%;
            box-sizing: border-box;
        }}
        .card-actions {{
            margin-top: 15px;
            display: flex;
            justify-content: flex-end;
        }}
    </style>
</head>
<body>
    <header>
        <h1>Panel de Leads - Córdoba Capital</h1>
        <p>Desarrollado por Lucas Conti (<a href="https://lucasconti.netlify.app" target="_blank" style="color:#60a5fa">lucasconti.netlify.app</a>)</p>
        <button class="save-btn" onclick="saveHTML()">💾 Guardar HTML actualizado</button>
    </header>

    <div class="filters">
        <select id="filterRubro" onchange="filterCards()">
            <option value="todos">Todos los rubros</option>
            <option value="Mueblerías">Mueblerías</option>
            <option value="Barberías">Barberías</option>
            <option value="Bares y Restaurantes">Bares y Restaurantes</option>
            <option value="Panaderías">Panaderías</option>
            <option value="Metalúrgicas e Industriales">Metalúrgicas e Industriales</option>
        </select>

        <select id="filterPrioridad" onchange="filterCards()">
            <option value="todas">Todas las prioridades</option>
            <option value="ALTA">Alta</option>
            <option value="MEDIA">Media</option>
            <option value="BAJA">Baja</option>
        </select>
    </div>

    <div class="grid" id="leadsGrid">
        {cards_html}
    </div>

    <script>
        function filterCards() {{
            const rubro = document.getElementById('filterRubro').value;
            const prioridad = document.getElementById('filterPrioridad').value;
            const cards = document.querySelectorAll('.lead-card');

            cards.forEach(card => {{
                const cardRubro = card.getAttribute('data-rubro');
                const cardPrioridad = card.getAttribute('data-prioridad');
                
                const matchRubro = (rubro === 'todos' || cardRubro === rubro);
                const matchPrioridad = (prioridad === 'todas' || cardPrioridad === prioridad);

                if (matchRubro && matchPrioridad) {{
                    card.style.display = 'flex';
                }} else {{
                    card.style.display = 'none';
                }}
            }});
        }}

        function updateStatus(select) {{
            const card = select.closest('.lead-card');
            card.setAttribute('data-estado', select.value);
        }}

        function saveHTML() {{
            const htmlContent = "<!DOCTYPE html>\\n" + document.documentElement.outerHTML;
            const blob = new Blob([htmlContent], {{ type: 'text/html' }});
            const a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = 'panel_leads.html';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        }}
    </script>
</body>
</html>
"""

    with open("/workspaces/Im-n-para-Leads/panel_leads.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Panel HTML generado exitosamente.")

if __name__ == "__main__":
    filtrar_y_preparar()
