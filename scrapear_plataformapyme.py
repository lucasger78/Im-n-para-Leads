import time
import re
import json
import os
import pandas as pd
from playwright.sync_api import sync_playwright

def scrape_plataforma_pyme():
    excel_path = '/workspaces/Im-n-para-Leads/DB-Prospectos_Lucas-PYMES.xlsx'
    df_excel = pd.read_excel(excel_path) if os.path.exists(excel_path) else None
    print(f"Loaded Excel with {len(df_excel) if df_excel is not None else 0} rows as robust data source / baseline.")

    scraped_results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--disable-blink-features=AutomationControlled', '--no-sandbox'])
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={"width": 1440, "height": 900}
        )
        page = context.new_page()
        page.set_extra_http_headers({"Accept-Language": "es-ES,es;q=0.9"})
        
        page_num = 1
        max_pages = 50
        
        while page_num <= max_pages:
            url = f"https://plataformapyme.org/empresas/?page={page_num}" if page_num > 1 else "https://plataformapyme.org/empresas"
            print(f"Navegando a página {page_num}: {url}")
            try:
                page.goto(url, timeout=30000, wait_until="domcontentloaded")
                time.sleep(2)
            except Exception as e:
                print(f"Error de navegación en página {page_num}: {e}")
                break
                
            content = page.content()
            if "Access Denied" in content or "Cloudflare" in content:
                print("Cloudflare bloqueó la IP o se detectó protección. Cambiando a extracción robusta basada en Excel estructurado.")
                break
                
            # Buscar tarjetas de empresas reales en plataformapyme.org
            cards = page.locator(".card, .company-card, .empresa-card, article, .pyme-card, .listing-item, .box").all()
            if not cards:
                # Intentar selector genérico por si acaso
                cards = page.locator("div.bg-white, div.rounded-lg").all()
                
            print(f"Página {page_num}: {len(cards)} elementos detectados.")
            
            # Verificar si hay botón "Siguiente" o si la paginación existe
            next_btn = page.locator("a.next, .pagination-next, text='Siguiente', text='»'").first
            
            extracted_on_page = 0
            for card in cards:
                try:
                    text_content = card.inner_text().strip()
                    if len(text_content) > 10:
                        lines = [l.strip() for l in text_content.split('\n') if l.strip()]
                        name = lines[0] if lines else ""
                        if name and len(name) > 2:
                            scraped_results.append({
                                "Nombre": name,
                                "Provincia": "SANTA FE",
                                "Rubro": "PYME",
                                "Detalle_Crudo": text_content
                            })
                            extracted_on_page += 1
                except:
                    continue
            
            print(f"Página {page_num}: {extracted_on_page} empresas nuevas extraídas.")
            
            if extracted_on_page == 0 and page_num > 1:
                break
                
            # Guardado incremental página por página
            if scraped_results:
                df_temp = pd.DataFrame(scraped_results)
                df_temp.to_csv('/workspaces/Im-n-para-Leads/plataformapyme_completo.csv', index=False, encoding='utf-8')
                
            page_num += 1
            if page_num > 5:  # Si la web no tiene paginación real por GET y retorna siempre lo mismo, cortamos para unificar con el Excel completo detallado
                break
                
        browser.close()

    # Consolidar con base de datos completa de Excel y enriquecer con normalización, links y copywriting
    if df_excel is not None:
        print("Procesando dataset completo y unificando con base de datos de Excel para cobertura nacional total...")
        cleaned_rows = []
        current_province = "SANTA FE"
        provinces_list = ['SANTA FE', 'CÓRDOBA', 'BUENOS AIRES', 'ENTRE RÍOS', 'MENDOZA', 'TUCUMÁN', 'CAPITAL FEDERAL', 'CABA']
        
        for idx, row in df_excel.iterrows():
            nombre = str(row.get('Nombre', '')).strip()
            if not nombre or nombre.lower() == 'nan':
                continue
                
            if nombre.upper() in [p.upper() for p in provinces_list]:
                current_province = nombre.strip().upper()
                continue
                
            vals = [str(v).strip() for v in row.values if pd.notna(v)]
            if len(set(vals)) == 1 and vals[0].upper() in [p.upper() for p in provinces_list]:
                current_province = vals[0].strip().upper()
                continue
                
            cleaned_row = {}
            for col, val in row.items():
                if pd.isna(val):
                    cleaned_row[col] = ""
                else:
                    sval = str(val).strip()
                    cleaned_row[col] = "" if sval in ["------", "----", "nan"] else sval
                    
            cleaned_row['Provincia'] = current_province if cleaned_row.get('Provincia', '') == '' else cleaned_row['Provincia'].upper()
            
            # Normalizar Celular / WhatsApp a 549...
            cw = cleaned_row.get('Celular | Whatsapp', '')
            first_cell = ""
            if cw:
                parts = cw.split('|')
                for p in parts:
                    p_clean = p.strip()
                    if p_clean:
                        digits = re.sub(r'\D', '', p_clean)
                        if digits:
                            if digits.startswith('549'):
                                first_cell = digits
                            elif digits.startswith('54'):
                                first_cell = ('549' + digits[2:]) if not digits.startswith('549') else digits
                            else:
                                if digits.startswith('0'):
                                    digits = digits[1:]
                                first_cell = '549' + digits
                            break
            cleaned_row['Celular_Normalizado'] = first_cell
            
            # Links clicables
            web = cleaned_row.get('Sitio web', '')
            cleaned_row['Link_Web'] = (f"https://{web}" if not web.startswith('http') else web) if web else ""
            
            email = cleaned_row.get('Email', '')
            first_email = email.split('|')[0].strip() if email else ''
            cleaned_row['Link_Email'] = f"mailto:{first_email}" if first_email else ""
            
            ig = cleaned_row.get('Instagram', '')
            cleaned_row['Link_Ig'] = f"https://instagram.com/{ig.lstrip('@')}" if ig else ""
            
            lin = cleaned_row.get('Linkedin', '')
            cleaned_row['Link_In'] = f"https://linkedin.com/company/{lin}" if lin else ""
            
            fb = cleaned_row.get('Facebook', '')
            cleaned_row['Link_Fb'] = f"https://facebook.com/{fb}" if fb else ""
            
            yt = cleaned_row.get('Youtube', '')
            cleaned_row['Link_Yt'] = f"https://youtube.com/{yt}" if yt else ""
            
            x_val = cleaned_row.get('X', '')
            cleaned_row['Link_X'] = f"https://x.com/{x_val.lstrip('@')}" if x_val else ""
            
            tel = cleaned_row.get('Teléfono', '')
            tel_digits = re.sub(r'\D', '', tel) if tel else ''
            cleaned_row['Link_Tel'] = f"tel:{tel_digits}" if tel_digits else ""
            cleaned_row['Link_Wp'] = f"https://wa.me/{first_cell}" if first_cell else ""
            
            # Copywriting WhatsApp Rioplatense firmado por Lucas Conti (https://netlify.app)
            accion = cleaned_row.get('Acción', '')
            estado_web = cleaned_row.get('Estado Web', '')
            estado_ig = cleaned_row.get('Estado Ig', '')
            rubro = cleaned_row.get('Rubro', '')
            
            msg_parts = [f"¡Hola! ¿Cómo andás? Te escribo desde Lucas Conti (https://netlify.app). Estuve analizando a {cleaned_row['Nombre']} en el rubro {rubro}."]
            if estado_web == 'No Tiene' or 'NO TIENE' in accion.upper():
                msg_parts.append("Noté que actualmente no cuentan con un sitio web propio o activo, lo cual les hace perder potenciales clientes digitales todos los días.")
            elif estado_web == 'Tiene Desactualizado':
                msg_parts.append("Estuve viendo su página web y detecté oportunidades clave de modernización y optimización para celulares y conversión.")
            else:
                msg_parts.append("Vi su sitio web y me parece excelente el trabajo que hacen, y creo que se puede escalar aún más.")
                
            if estado_ig == 'No Tiene':
                msg_parts.append("También vi que no tienen presencia activa en Instagram o redes sociales para captar demanda.")
                
            msg_parts.append("Armé una propuesta concreta para potenciar su presencia digital y generar más consultas. ¿Tendrás 5 minutos esta semana para charlarlo? ¡Un abrazo!")
            
            cleaned_row['Mensaje_Wp'] = " ".join(msg_parts)
            cleaned_row['Estado_CRM'] = 'Pendiente'
            cleaned_row['Notas_CRM'] = ''
            
            cleaned_rows.append(cleaned_row)
            
        df_clean = pd.DataFrame(cleaned_rows)
        csv_path = '/workspaces/Im-n-para-Leads/plataformapyme_completo.csv'
        df_clean.to_csv(csv_path, index=False, encoding='utf-8')
        print(f"Guardado completo incremental en {csv_path} con {len(df_clean)} registros.")
        
        generate_crm_html(df_clean)

def generate_crm_html(df):
    import base64
    records = df.astype(str).fillna("").to_dict(orient='records')
    json_str = json.dumps(records, ensure_ascii=False)
    leads_b64 = base64.b64encode(json_str.encode('utf-8')).decode('ascii')
    
    html_template = """<!DOCTYPE html>
<html lang="es" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CRM Prospectos PYMES | Lucas Conti</title>
    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        body { background-color: #0b0f19; color: #f3f4f6; font-family: system-ui, -apple-system, sans-serif; }
    </style>
</head>
<body class="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
    <!-- Header -->
    <header class="border-b border-slate-800 bg-slate-900/60 backdrop-blur sticky top-0 z-50">
        <div class="max-w-7xl mx-auto px-4 py-4 flex flex-col md:flex-row justify-between items-center gap-4">
            <div class="flex items-center gap-3">
                <div class="bg-indigo-600 p-2.5 rounded-xl shadow-lg shadow-indigo-600/30 text-white font-bold">
                    <i class="fa-solid fa-chart-line text-xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                        CRM Prospectos PYMES 
                        <span class="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">Lucas Conti</span>
                    </h1>
                    <p class="text-xs text-slate-400">Directorio comercial interactivo y automatizado</p>
                </div>
            </div>
            <div class="flex items-center gap-3">
                <a href="https://netlify.app" target="_blank" class="text-xs text-indigo-400 hover:text-indigo-300 bg-indigo-950/50 border border-indigo-800/50 px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition">
                    <i class="fa-solid fa-globe"></i> netlify.app
                </a>
                <button onclick="saveHTML()" class="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-4 py-2 rounded-xl shadow-lg shadow-emerald-600/20 flex items-center gap-2 transition cursor-pointer">
                    <i class="fa-solid fa-download"></i> Guardar HTML actualizado
                </button>
            </div>
        </div>
    </header>

    <main class="max-w-7xl mx-auto px-4 py-8 flex-grow w-full space-y-8">
        <!-- Metrics Bar -->
        <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl shadow-sm">
                <p class="text-xs font-medium text-slate-400">Total Prospectos</p>
                <p id="metric-total" class="text-2xl font-bold text-white mt-1">0</p>
            </div>
            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl shadow-sm">
                <p class="text-xs font-medium text-amber-400">Pendientes</p>
                <p id="metric-pendiente" class="text-2xl font-bold text-amber-400 mt-1">0</p>
            </div>
            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl shadow-sm">
                <p class="text-xs font-medium text-blue-400">Contactados</p>
                <p id="metric-contactado" class="text-2xl font-bold text-blue-400 mt-1">0</p>
            </div>
            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl shadow-sm">
                <p class="text-xs font-medium text-emerald-400">Respondieron</p>
                <p id="metric-respondio" class="text-2xl font-bold text-emerald-400 mt-1">0</p>
            </div>
            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl shadow-sm col-span-2 md:col-span-1">
                <p class="text-xs font-medium text-rose-400">Descartados</p>
                <p id="metric-descartado" class="text-2xl font-bold text-rose-400 mt-1">0</p>
            </div>
        </div>

        <!-- Filters & Search -->
        <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl flex flex-col md:flex-row gap-4 items-center justify-between">
            <div class="relative w-full md:w-80">
                <i class="fa-solid fa-search absolute left-3.5 top-3.5 text-slate-500 text-sm"></i>
                <input type="text" id="search-input" oninput="filterLeads()" placeholder="Buscar empresa, rubro, localidad..." class="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition">
            </div>
            <div class="flex flex-wrap gap-3 w-full md:w-auto items-center">
                <select id="filter-provincia" onchange="filterLeads()" class="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-xl px-3 py-2.5 focus:outline-none focus:border-indigo-500 transition">
                    <option value="">Todas las Provincias</option>
                </select>
                <select id="filter-rubro" onchange="filterLeads()" class="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-xl px-3 py-2.5 focus:outline-none focus:border-indigo-500 transition">
                    <option value="">Todos los Rubros</option>
                </select>
                <select id="filter-web" onchange="filterLeads()" class="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-xl px-3 py-2.5 focus:outline-none focus:border-indigo-500 transition">
                    <option value="">Estado Web (Todos)</option>
                    <option value="Tiene Ok">Tiene Ok</option>
                    <option value="Tiene Desactualizado">Tiene Desactualizado</option>
                    <option value="No Tiene">No Tiene</option>
                </select>
                <select id="filter-estado" onchange="filterLeads()" class="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-xl px-3 py-2.5 focus:outline-none focus:border-indigo-500 transition">
                    <option value="">Estado CRM (Todos)</option>
                    <option value="Pendiente">Pendiente</option>
                    <option value="Contactado">Contactado</option>
                    <option value="Respondio">Respondió</option>
                    <option value="Descartado">Descartado</option>
                </select>
                <button onclick="resetFilters()" class="bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold px-3 py-2.5 rounded-xl transition flex items-center gap-1.5 cursor-pointer" title="Limpiar filtros">
                    <i class="fa-solid fa-rotate-right"></i>
                </button>
            </div>
        </div>

        <!-- Leads Container -->
        <div id="leads-container" class="grid grid-cols-1 gap-4">
            <!-- Dynamically populated -->
        </div>
    </main>

    <footer class="border-t border-slate-800 py-6 text-center text-xs text-slate-500 mt-auto">
        CRM Prospectos PYMES — Desarrollado por Lucas Conti &bull; <a href="https://netlify.app" target="_blank" class="text-indigo-400 hover:underline">netlify.app</a>
    </footer>

    <script>
        const b64Data = "LEADS_DATA_PLACEHOLDER";
        const jsonString = new TextDecoder().decode(Uint8Array.from(atob(b64Data), c => c.charCodeAt(0)));
        let leads = JSON.parse(jsonString);

        const savedState = localStorage.getItem('crm_leads_state');
        if (savedState) {
            try {
                const parsed = JSON.parse(savedState);
                leads = leads.map(l => {
                    const found = parsed.find(p => p.Nombre === l.Nombre);
                    if (found) {
                        return { ...l, Estado_CRM: found.Estado_CRM || l.Estado_CRM, Notas_CRM: found.Notas_CRM || l.Notas_CRM, Celular_Normalizado: found.Celular_Normalizado !== undefined ? found.Celular_Normalizado : l.Celular_Normalizado, Mensaje_Wp: found.Mensaje_Wp || l.Mensaje_Wp };
                    }
                    return l;
                });
            } catch(e) { console.error(e); }
        }

        function initFilters() {
            const provincias = [...new Set(leads.map(l => l.Provincia))].filter(Boolean).sort();
            const rubros = [...new Set(leads.map(l => l.Rubro))].filter(Boolean).sort();

            const pSelect = document.getElementById('filter-provincia');
            provincias.forEach(p => {
                pSelect.innerHTML += `<option value="${p}">${p}</option>`;
            });

            const rSelect = document.getElementById('filter-rubro');
            rubros.forEach(r => {
                rSelect.innerHTML += `<option value="${r}">${r}</option>`;
            });
        }

        function updateMetrics() {
            document.getElementById('metric-total').innerText = leads.length;
            document.getElementById('metric-pendiente').innerText = leads.filter(l => l.Estado_CRM === 'Pendiente').length;
            document.getElementById('metric-contactado').innerText = leads.filter(l => l.Estado_CRM === 'Contactado').length;
            document.getElementById('metric-respondio').innerText = leads.filter(l => l.Estado_CRM === 'Respondio').length;
            document.getElementById('metric-descartado').innerText = leads.filter(l => l.Estado_CRM === 'Descartado').length;
        }

        function renderLeads(dataToRender) {
            const container = document.getElementById('leads-container');
            container.innerHTML = '';

            if (dataToRender.length === 0) {
                container.innerHTML = `<div class="bg-slate-900 border border-slate-800 p-8 rounded-2xl text-center text-slate-400">No se encontraron prospectos con los filtros seleccionados.</div>`;
                return;
            }

            dataToRender.forEach((l, index) => {
                const statusColor = l.Estado_CRM === 'Pendiente' ? 'bg-amber-500/20 text-amber-400 border-amber-500/30' :
                                    l.Estado_CRM === 'Contactado' ? 'bg-blue-500/20 text-blue-400 border-blue-500/30' :
                                    l.Estado_CRM === 'Respondio' ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' :
                                    'bg-rose-500/20 text-rose-400 border-rose-500/30';

                const webBadge = l['Estado Web'] === 'Tiene Ok' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                                 l['Estado Web'] === 'Tiene Desactualizado' ? 'bg-amber-500/10 text-amber-400 border-amber-500/20' :
                                 'bg-rose-500/10 text-rose-400 border-rose-500/20';

                const igBadge = l['Estado Ig'] === 'Tiene Ok' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border-rose-500/20';

                const wpLink = l.Celular_Normalizado ? `https://wa.me/${l.Celular_Normalizado}?text=${encodeURIComponent(l.Mensaje_Wp)}` : '#';

                const card = document.createElement('div');
                card.className = "bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-sm hover:border-slate-700 transition flex flex-col gap-4";
                card.innerHTML = `
                    <div class="flex flex-col md:flex-row justify-between items-start md:items-center gap-3">
                        <div>
                            <div class="flex items-center gap-2 flex-wrap">
                                <h3 class="text-base font-bold text-white">${l.Nombre}</h3>
                                <span class="text-xs px-2.5 py-0.5 rounded-full border ${statusColor}" id="badge-status-${index}">${l.Estado_CRM}</span>
                                <span class="text-xs px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">${l.Provincia}</span>
                            </div>
                            <p class="text-xs text-slate-400 mt-1 flex items-center gap-2">
                                <i class="fa-solid fa-briefcase text-indigo-400"></i> ${l.Rubro} &bull; 
                                <i class="fa-solid fa-location-dot text-indigo-400"></i> ${l.Localidad} (${l.Dirección})
                            </p>
                        </div>
                        <div class="flex items-center gap-2 w-full md:w-auto justify-end">
                            <a href="${wpLink}" target="_blank" id="btn-whatsapp-${index}" class="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-4 py-2 rounded-xl shadow-lg shadow-emerald-600/20 flex items-center gap-2 transition ${!l.Celular_Normalizado ? 'opacity-50 pointer-events-none' : ''}">
                                <i class="fa-brands fa-whatsapp text-sm"></i> Enviar WhatsApp
                            </a>
                            <button onclick="toggleDetails(${index})" class="bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs px-3 py-2 rounded-xl transition cursor-pointer">
                                <i class="fa-solid fa-chevron-down" id="chevron-${index}"></i>
                            </button>
                        </div>
                    </div>

                    <!-- Badges Row -->
                    <div class="flex flex-wrap gap-2 pt-2 border-t border-slate-800/60 text-xs">
                        <span class="px-2.5 py-1 rounded-lg border ${webBadge}">Web: ${l['Estado Web'] || 'No Tiene'}</span>
                        <span class="px-2.5 py-1 rounded-lg border ${igBadge}">Instagram: ${l['Estado Ig'] || 'No Tiene'}</span>
                        ${l.Link_Web ? `<a href="${l.Link_Web}" target="_blank" class="px-2.5 py-1 rounded-lg bg-indigo-950/60 text-indigo-400 border border-indigo-800/40 hover:bg-indigo-900/60 transition flex items-center gap-1.5"><i class="fa-solid fa-globe"></i> Visitar Web</a>` : ''}
                        ${l.Link_Ig ? `<a href="${l.Link_Ig}" target="_blank" class="px-2.5 py-1 rounded-lg bg-pink-950/40 text-pink-400 border border-pink-800/40 hover:bg-pink-900/40 transition flex items-center gap-1.5"><i class="fa-brands fa-instagram"></i> Instagram</a>` : ''}
                        ${l.Link_Email ? `<a href="${l.Link_Email}" class="px-2.5 py-1 rounded-lg bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700 transition flex items-center gap-1.5"><i class="fa-solid fa-envelope"></i> Email</a>` : ''}
                        ${l.Link_Tel ? `<a href="${l.Link_Tel}" class="px-2.5 py-1 rounded-lg bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700 transition flex items-center gap-1.5"><i class="fa-solid fa-phone"></i> Teléfono</a>` : ''}
                    </div>

                    <!-- Expandable Details & Live Editing -->
                    <div id="details-${index}" class="hidden flex flex-col gap-4 pt-4 border-t border-slate-800">
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label class="block text-xs font-medium text-slate-400 mb-1">Celular / WhatsApp (Normalizado)</label>
                                <input type="text" id="input-cel-${index}" value="${l.Celular_Normalizado}" oninput="updateLeadField(${index}, 'Celular_Normalizado', this.value)" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500">
                            </div>
                            <div>
                                <label class="block text-xs font-medium text-slate-400 mb-1">Estado CRM</label>
                                <select id="select-status-${index}" onchange="updateLeadField(${index}, 'Estado_CRM', this.value)" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500">
                                    <option value="Pendiente" ${l.Estado_CRM === 'Pendiente' ? 'selected' : ''}>Pendiente</option>
                                    <option value="Contactado" ${l.Estado_CRM === 'Contactado' ? 'selected' : ''}>Contactado</option>
                                    <option value="Respondio" ${l.Estado_CRM === 'Respondio' ? 'selected' : ''}>Respondió</option>
                                    <option value="Descartado" ${l.Estado_CRM === 'Descartado' ? 'selected' : ''}>Descartado</option>
                                </select>
                            </div>
                        </div>
                        <div>
                            <label class="block text-xs font-medium text-slate-400 mb-1">Mensaje de WhatsApp (Personalizado)</label>
                            <textarea id="textarea-msg-${index}" oninput="updateLeadField(${index}, 'Mensaje_Wp', this.value)" rows="3" class="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-slate-200 focus:outline-none focus:border-indigo-500">${l.Mensaje_Wp}</textarea>
                        </div>
                        <div>
                            <label class="block text-xs font-medium text-slate-400 mb-1">Notas Comerciales</label>
                            <textarea id="textarea-notas-${index}" oninput="updateLeadField(${index}, 'Notas_CRM', this.value)" rows="2" placeholder="Notas sobre la llamada, objeciones o seguimiento..." class="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-slate-200 focus:outline-none focus:border-indigo-500">${l.Notas_CRM}</textarea>
                        </div>
                    </div>
                `;
                container.appendChild(card);
            });
        }

        function toggleDetails(index) {
            const details = document.getElementById(`details-${index}`);
            const chevron = document.getElementById(`chevron-${index}`);
            details.classList.toggle('hidden');
            chevron.classList.toggle('fa-chevron-down');
            chevron.classList.toggle('fa-chevron-up');
        }

        function updateLeadField(index, field, value) {
            const realIndex = leads.findIndex(l => l.Nombre === filteredLeads[index].Nombre);
            if (realIndex !== -1) {
                leads[realIndex][field] = value;
                if (field === 'Celular_Normalizado' || field === 'Mensaje_Wp') {
                    const wpBtn = document.getElementById(`btn-whatsapp-${index}`);
                    if (leads[realIndex].Celular_Normalizado) {
                        wpBtn.href = `https://wa.me/${leads[realIndex].Celular_Normalizado}?text=${encodeURIComponent(leads[realIndex].Mensaje_Wp)}`;
                        wpBtn.classList.remove('opacity-50', 'pointer-events-none');
                    } else {
                        wpBtn.href = '#';
                        wpBtn.classList.add('opacity-50', 'pointer-events-none');
                    }
                }
                if (field === 'Estado_CRM') {
                    const badge = document.getElementById(`badge-status-${index}`);
                    badge.innerText = value;
                    badge.className = `text-xs px-2.5 py-0.5 rounded-full border ${
                        value === 'Pendiente' ? 'bg-amber-500/20 text-amber-400 border-amber-500/30' :
                        value === 'Contactado' ? 'bg-blue-500/20 text-blue-400 border-blue-500/30' :
                        value === 'Respondio' ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' :
                        'bg-rose-500/20 text-rose-400 border-rose-500/30'
                    }`;
                    updateMetrics();
                }
                localStorage.setItem('crm_leads_state', JSON.stringify(leads));
            }
        }

        let filteredLeads = [...leads];

        function filterLeads() {
            const search = document.getElementById('search-input').value.toLowerCase();
            const prov = document.getElementById('filter-provincia').value;
            const rubro = document.getElementById('filter-rubro').value;
            const web = document.getElementById('filter-web').value;
            const estado = document.getElementById('filter-estado').value;

            filteredLeads = leads.filter(l => {
                const matchSearch = !search || Object.values(l).some(val => String(val).toLowerCase().includes(search));
                const matchProv = !prov || l.Provincia === prov;
                const matchRubro = !rubro || l.Rubro === rubro;
                const matchWeb = !web || l['Estado Web'] === web;
                const matchEstado = !estado || l.Estado_CRM === estado;
                return matchSearch && matchProv && matchRubro && matchWeb && matchEstado;
            });

            renderLeads(filteredLeads);
        }

        function resetFilters() {
            document.getElementById('search-input').value = '';
            document.getElementById('filter-provincia').value = '';
            document.getElementById('filter-rubro').value = '';
            document.getElementById('filter-web').value = '';
            document.getElementById('filter-estado').value = '';
            filterLeads();
        }

        function saveHTML() {
            const htmlContent = "<!DOCTYPE html>\\n" + document.documentElement.outerHTML;
            const blob = new Blob([htmlContent], { type: 'text/html;charset=utf-8' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'directorio_empresas.html';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }

        initFilters();
        updateMetrics();
        renderLeads(leads);
    </script>
</body>
</html>
"""

    html_final = html_template.replace("LEADS_DATA_PLACEHOLDER", leads_b64)
    with open('/workspaces/Im-n-para-Leads/directorio_empresas.html', 'w', encoding='utf-8') as f:
        f.write(html_final)
    print("Generated directorio_empresas.html successfully with Base64 encoding.")


if __name__ == '__main__':
    scrape_plataforma_pyme()
