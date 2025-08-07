# -*- coding: utf-8 -*-

# --- Importaciones ---
import requests
import pandas as pd
import os
import google.generativeai as genai
import json
import re
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor # NUEVO: Para hacer la fuerza bruta más rápida

# --- Configuración Inicial ---
load_dotenv()
print("🐍 OSINT Scraper v3.0 (con Fuerza Bruta de Directorios) Iniciado 🐍")

# --- Módulo 0: Funciones de Utilidad ---

def get_safe_filename_from_url(url: str) -> str:
    """Crea un nombre de archivo seguro a partir de una URL."""
    domain = urlparse(url).netloc
    safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', domain)
    return safe_name

# --- Módulo 1: Fuerza Bruta de Directorios ---

def check_directory(base_url, directory):
    """
    # NUEVO: Comprueba si un directorio existe en la URL base.
    """
    # Nos aseguramos de que la URL termine con una barra para unir directorios
    if not base_url.endswith('/'):
        base_url += '/'
    
    target_url = urljoin(base_url, directory)
    
    try:
        # Usamos HEAD en lugar de GET para ser más rápidos y sigilosos.
        # Solo necesitamos saber si existe, no descargar el contenido todavía.
        response = requests.head(target_url, timeout=5, allow_redirects=True)
        # Consideramos éxito si el código es menor a 400 (ej. 200 OK, 301 Redirect)
        if response.status_code < 400:
            print(f"   [+] Directorio Encontrado: {target_url} (Status: {response.status_code})")
            return target_url
    except requests.exceptions.RequestException:
        # Ignoramos errores de conexión durante la fuerza bruta
        pass
    return None

def brute_force_directories(base_url, wordlist_path):
    """
    # NUEVO: Realiza una búsqueda por fuerza bruta de directorios usando una wordlist.
    """
    found_directories = []
    try:
        with open(wordlist_path, 'r') as f:
            directories = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"❌ CRÍTICO: No se encontró el archivo de wordlist en '{wordlist_path}'")
        return []

    print(f"\n--- 💣 Etapa 1: Iniciando Fuerza Bruta de Directorios contra {base_url} ---")
    print(f"--- Usando la wordlist: {wordlist_path} con {len(directories)} palabras ---")

    # Usamos un ThreadPool para hacer muchas peticiones en paralelo y acelerar el proceso
    with ThreadPoolExecutor(max_workers=50) as executor:
        # Creamos una tarea para cada directorio en la wordlist
        futures = [executor.submit(check_directory, base_url, d) for d in directories]
        for future in futures:
            result = future.result()
            if result:
                found_directories.append(result)

    print(f"--- ✅ Fuerza Bruta Completada. Se encontraron {len(found_directories)} directorios. ---")
    return found_directories

# --- Módulo 2 y 3 (ligeramente modificados) ---

def fetch_content(url: str): # La lógica de manejo de errores ya está aquí
    # ... (código sin cambios de la v2) ...
    try:
        user_agent = os.getenv("USER_AGENT", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)")
        headers = {'User-Agent': user_agent}
        print(f"🔎 Explorando: {url}")
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        return response
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            print(f"   ⚠️ Contenido no encontrado (Error 404) en: {url}. Omitiendo.")
        else:
            print(f"   ❌ Error HTTP {e.response.status_code} al acceder a {url}. Omitiendo.")
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Error de conexión al acceder a {url}: {e}. Omitiendo.")
    return None


def discover_resources(response: requests.Response):
    # ... (código sin cambios de la v2) ...
    base_url = response.url
    domain = urlparse(base_url).netloc
    soup = BeautifulSoup(response.text, 'lxml')
    
    resources = { "internal_links": set(), "documents": set(), "emails": set() }
    email_regex = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    resources["emails"].update(re.findall(email_regex, response.text))

    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href']
        if not href or href.startswith('#'): continue
            
        full_url = urljoin(base_url, href)
        
        if href.startswith('mailto:'):
            resources["emails"].add(href.replace('mailto:', ''))
        elif any(full_url.endswith(ext) for ext in ['.pdf', '.docx', '.xlsx', '.pptx', '.zip', '.csv']):
            resources["documents"].add(full_url)
        elif urlparse(full_url).netloc == domain:
            resources["internal_links"].add(full_url)
            
    print(f"   Discovered: {len(resources['internal_links'])} links, {len(resources['documents'])} docs, {len(resources['emails'])} emails.")
    return resources


def analyze_with_gemini(html_content: str, url: str):
    # ... (código sin cambios de la v2) ...
    api_key = os.getenv("GOOGLE_API_KEY")
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""
        Analiza el HTML de {url} y extrae la siguiente información en formato JSON:
        1. "titulo": El título principal.
        2. "resumen_profundo": Un resumen detallado (4-5 frases) del propósito y contenido de la página.
        3. "entidades_clave": Nombres de personas, organizaciones o lugares mencionados.
        4. "posibles_contactos": Nombres de personas o roles (ej. 'Director de Prensa') con sus correos o teléfonos si están disponibles en el texto.
        5. "tono_sentimiento": El tono general del texto (ej. 'Oficial', 'Informativo', 'Promocional').
        IMPORTANTE: Devuelve solo el JSON.
        HTML:
        ```html
        {html_content}
        ```
        """
        
        print(f"🧠 Analizando semánticamente {url} con Gemini...")
        response = model.generate_content(prompt)
        clean_json_response = response.text.strip().replace('```json', '').replace('```', '')
        extracted_data = json.loads(clean_json_response)
        extracted_data['fuente_url'] = url
        print("   ✅ Análisis de Gemini completado.")
        return extracted_data
    except Exception as e:
        print(f"   ❌ Error en análisis con Gemini para {url}: {e}")
        return None

# --- Módulo 4: Orquestador Principal (Actualizado) ---

def main():
    """
    # MEJORADO: Orquesta la fuerza bruta, el rastreo y el análisis.
    """
    if not os.getenv("GOOGLE_API_KEY"):
        print("CRÍTICO: La GOOGLE_API_KEY no está configurada en el archivo .env. Saliendo.")
        return

    start_url = input("Introduce la URL base para el ataque (ej. http://ejemplo.com): ")
    wordlist_path = input("Introduce la ruta a tu wordlist (ej. common_dirs.txt): ")
    
    if not start_url.strip() or not wordlist_path.strip():
        print("URL o ruta de wordlist no válida. Saliendo.")
        return

    file_prefix = get_safe_filename_from_url(start_url)
    output_dir = f"Resultados_{file_prefix}"

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"📂 Directorio de resultados creado en: '{output_dir}/'")
    
    # --- ETAPA 1 ---
    discovered_dirs = brute_force_directories(start_url, wordlist_path)
    
    if not discovered_dirs:
        print("No se encontraron directorios válidos. El análisis no puede continuar.")
        return
        
    # Guardamos los directorios encontrados
    dir_filename = f"{output_dir}/{file_prefix}_directorios_encontrados.csv"
    df_dirs = pd.DataFrame(discovered_dirs, columns=["URL_Directorio_Encontrado"])
    df_dirs.to_csv(dir_filename, index=False, encoding='utf-8-sig')
    print(f"💾 Lista de directorios guardada en '{dir_filename}'")

    # --- ETAPA 2 y 3 ---
    print("\n--- 🌐 Etapa 2 y 3: Iniciando Rastreo y Análisis Semántico de los directorios encontrados ---")
    urls_to_visit = set(discovered_dirs) # Empezamos con los directorios encontrados
    visited_urls = set()
    all_documents = set()
    all_emails = set()
    all_semantic_data = []
    
    # Limitamos para no excedernos, pero ahora partimos de una base más sólida
    max_pages_to_crawl = len(discovered_dirs) * 2 
    
    while urls_to_visit and len(visited_urls) < max_pages_to_crawl:
        current_url = urls_to_visit.pop()
        if current_url in visited_urls:
            continue
        visited_urls.add(current_url)
        
        response = fetch_content(current_url)
        if not response or 'text/html' not in response.headers.get('Content-Type', ''):
            continue

        discovered = discover_resources(response)
        all_documents.update(discovered["documents"])
        all_emails.update(discovered["emails"])
        
        for link in discovered["internal_links"]:
            if link not in visited_urls:
                urls_to_visit.add(link)

        semantic_info = analyze_with_gemini(response.text, current_url)
        if semantic_info:
            all_semantic_data.append(semantic_info)

    print("\n--- 🏁 ANÁLISIS PROFUNDO COMPLETADO 🏁 ---")

    # --- Guardado de Resultados ---
    if all_semantic_data:
        filename = f"{output_dir}/{file_prefix}_analisis_semantico_total.csv"
        pd.DataFrame(all_semantic_data).to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 {len(all_semantic_data)} análisis semánticos guardados en '{filename}'")
    if all_documents:
        filename = f"{output_dir}/{file_prefix}_documentos_totales.csv"
        pd.DataFrame(list(all_documents), columns=["URL_Documento"]).to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 {len(all_documents)} documentos descubiertos guardados en '{filename}'")
    if all_emails:
        filename = f"{output_dir}/{file_prefix}_emails_totales.csv"
        pd.DataFrame(list(all_emails), columns=["Email"]).to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 {len(all_emails)} correos descubiertos guardados en '{filename}'")


if __name__ == "__main__":
    main()