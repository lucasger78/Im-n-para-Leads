import pandas as pd
import re
import json
import os

excel_path = '/workspaces/Im-n-para-Leads/DB-Prospectos_Lucas-PYMES.xlsx'
df = pd.read_excel(excel_path)

print(f"Total rows loaded: {len(df)}")

# 1. Cleaning: Detect province separator rows, assign province, delete separator rows
# A separator row has the same value or is identified by province names (e.g. SANTA FE, CÓRDOBA)
provinces = ['SANTA FE', 'CÓRDOBA', 'BUENOS AIRES', 'ENTRE RÍOS', 'MENDOZA', 'TUCUMÁN']

cleaned_rows = []
current_province = "SANTA FE" # Default start

for idx, row in df.iterrows():
    nombre = str(row['Nombre']).strip() if pd.notna(row['Nombre']) else ""
    direccion = str(row['Dirección']).strip() if pd.notna(row['Dirección']) else ""
    
    # Check if this row is a province separator
    # A separator row often has the same string across multiple columns or matches a known province name
    is_separator = False
    if nombre.upper() in [p.upper() for p in ['SANTA FE', 'CÓRDOBA', 'BUENOS AIRES', 'ENTRE RÍOS', 'MENDOZA', 'TUCUMÁN', 'SANTA FE ']]:
        is_separator = True
        current_province = nombre.strip()
        continue
    
    # Also check if all values (or most) equal the Nombre
    vals = [str(v).strip() for v in row.values if pd.notna(v)]
    if len(set(vals)) == 1 and vals[0].upper() in ['SANTA FE', 'CÓRDOBA', 'BUENOS AIRES', 'ENTRE RÍOS']:
        current_province = vals[0].strip()
        continue

    # Clean '------' to empty string
    cleaned_row = {}
    for col, val in row.items():
        if pd.isna(val):
            cleaned_row[col] = ""
        else:
            sval = str(val).strip()
            if sval == "------" or sval == "----":
                cleaned_row[col] = ""
            else:
                cleaned_row[col] = sval
                
    cleaned_row['Provincia'] = current_province
    
    # Extract first valid cell phone from Celular | Whatsapp and normalize to 549... without spaces or dashes
    cw = cleaned_row.get('Celular | Whatsapp', '')
    first_cell = ""
    if cw:
        parts = cw.split('|')
        for p in parts:
            p_clean = p.strip()
            if p_clean:
                # Extract digits
                digits = re.sub(r'\D', '', p_clean)
                if digits:
                    # Normalize: if starts with 549, keep. If starts with 54, insert 9 after 54 if not present. If starts with 0 or area code, format to 549...
                    if digits.startswith('549'):
                        first_cell = digits
                    elif digits.startswith('54'):
                        if not digits.startswith('549'):
                            first_cell = '549' + digits[2:]
                        else:
                            first_cell = digits
                    else:
                        # e.g. 03492... or 3492...
                        if digits.startswith('0'):
                            digits = digits[1:]
                        first_cell = '549' + digits
                    break
    cleaned_row['Celular_Normalizado'] = first_cell

    # 2. Real Links generation
    # Web
    web = cleaned_row.get('Sitio web', '')
    if web and not web.startswith('http'):
        cleaned_row['Link_Web'] = f"https://{web}"
    else:
        cleaned_row['Link_Web'] = web if web else ""

    # Email
    email = cleaned_row.get('Email', '')
    # If multiple emails separated by |, take first or mailto both
    first_email = email.split('|')[0].strip() if email else ''
    cleaned_row['Link_Email'] = f"mailto:{first_email}" if first_email else ""

    # Instagram
    ig = cleaned_row.get('Instagram', '')
    if ig:
        ig_clean = ig.lstrip('@')
        cleaned_row['Link_Ig'] = f"https://instagram.com/{ig_clean}"
    else:
        cleaned_row['Link_Ig'] = ""

    # Linkedin
    lin = cleaned_row.get('Linkedin', '')
    if lin:
        cleaned_row['Link_In'] = f"https://linkedin.com/company/{lin}"
    else:
        cleaned_row['Link_In'] = ""

    # Facebook
    fb = cleaned_row.get('Facebook', '')
    if fb:
        cleaned_row['Link_Fb'] = f"https://facebook.com/{fb}"
    else:
        cleaned_row['Link_Fb'] = ""

    # YouTube
    yt = cleaned_row.get('Youtube', '')
    if yt:
        cleaned_row['Link_Yt'] = f"https://youtube.com/{yt}"
    else:
        cleaned_row['Link_Yt'] = ""

    # X
    x_val = cleaned_row.get('X', '')
    if x_val:
        x_clean = x_val.lstrip('@')
        cleaned_row['Link_X'] = f"https://x.com/{x_clean}"
    else:
        cleaned_row['Link_X'] = ""

    # Teléfono
    tel = cleaned_row.get('Teléfono', '')
    tel_digits = re.sub(r'\D', '', tel) if tel else ''
    cleaned_row['Link_Tel'] = f"tel:{tel_digits}" if tel_digits else ""

    # WhatsApp Link
    if first_cell:
        cleaned_row['Link_Wp'] = f"https://wa.me/{first_cell}"
    else:
        cleaned_row['Link_Wp'] = ""

    # 3. Copywriting: WhatsApp message in Rioplatense Spanish signed by Lucas Conti (https://netlify.app)
    # Personalized based on: Acción, Estado Web, Estado Ig, Rubro
    accion = cleaned_row.get('Acción', '')
    estado_web = cleaned_row.get('Estado Web', '')
    estado_ig = cleaned_row.get('Estado Ig', '')
    rubro = cleaned_row.get('Rubro', '')
    nombre_empresa = cleaned_row.get('Nombre', '')

    msg_parts = [f"¡Hola! ¿Cómo andás? Te escribo desde Lucas Conti (https://netlify.app). Estuve analizando a {nombre_empresa} en el rubro {rubro}."]
    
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
csv_path = '/workspaces/Im-n-para-Leads/leads_directorio_limpio.csv'
df_clean.to_csv(csv_path, index=False, encoding='utf-8')
print(f"Processed {len(df_clean)} real companies. Saved to {csv_path}")
