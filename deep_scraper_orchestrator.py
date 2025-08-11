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
from concurrent.futures import ThreadPoolExecutor # Para fuerza bruta rápida
import time

# --- Configuración Inicial ---
load_dotenv()
print("🐍 Suite OSINT v5.0 (Reconocimiento + Auditoría Profunda) Iniciada 🐍")
print("🚨 ADVERTENCIA: Esta herramienta es potente. Úsala de forma legal, ética y responsable. 🚨")

# --- Módulo 0: Funciones de Utilidad y Red ---

def get_safe_filename_from_url(url: str) -> str:
    """Crea un nombre de archivo seguro a partir de una URL para usarlo como prefijo."""
    domain = urlparse(url).netloc
    return re.sub(r'[^a-zA-Z0-9_-]', '_', domain)

def fetch_content(url: str) -> requests.Response | None:
    """Obtiene la respuesta completa de una URL, manejando errores comunes."""
    try:
        user_agent = os.getenv("USER_AGENT", "Mozilla/5.0")
        headers = {'User-Agent': user_agent}
        print(f"🔎 Explorando: {url}")
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        return response
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Error de conexión o HTTP en {url}. Omitiendo. ({e})")
    return None

# --- Módulo 1: Fuerza Bruta de Directorios ---

def check_directory(base_url, directory):
    """Comprueba si un directorio existe en la URL base de forma eficiente."""
    if not base_url.endswith('/'): base_url += '/'
    target_url = urljoin(base_url, directory)
    try:
        response = requests.head(target_url, timeout=5, allow_redirects=True)
        if response.status_code < 400:
            print(f"   [+] Directorio Válido: {target_url} (Status: {response.status_code})")
            return target_url
    except requests.exceptions.RequestException:
        pass
    return None

def brute_force_directories(base_url, wordlist_path):
    """Realiza una búsqueda por fuerza bruta de directorios usando una wordlist y múltiples hilos."""
    found_directories = []
    try:
        with open(wordlist_path, 'r') as f:
            directories = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"❌ CRÍTICO: No se encontró el archivo de wordlist en '{wordlist_path}'")
        return []

    print(f"\n--- 💣 Etapa 1: Iniciando Fuerza Bruta de Directorios contra {base_url} ---")
    print(f"--- Usando la wordlist: {wordlist_path} con {len(directories)} palabras ---")

    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = [executor.submit(check_directory, base_url, d) for d in directories]
        for future in futures:
            if result := future.result():
                found_directories.append(result)

    print(f"--- ✅ Fuerza Bruta Completada. Se encontraron {len(found_directories)} directorios. ---")
    return found_directories

# --- Módulo 2: Análisis de Contenido Profundo con IA ---

def analyze_page_with_gemini(html_content: str, url: str) -> dict:
    """Realiza un análisis multi-especialista de la página con Gemini."""
    api_key = os.getenv("GOOGLE_API_KEY")
    results = {"pii_data": [], "document_links": [], "product_data": []}
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash')
        
        prompt = f"""
        Actúa como un sistema de análisis de contenido multifacético. Analiza el HTML de {url} y extrae la siguiente información estructurada en un único objeto JSON.

        **Tarea 1: Analista de Inteligencia (OSINT)**
        Busca Información de Identificación Personal (PII): nombres completos, emails y números de teléfono.

        **Tarea 2: Archivista de Documentos**
        Busca enlaces a archivos: .pdf, .docx, .xlsx, .csv, .json.

        **Tarea 3: Analista de E-commerce**
        Si es una página de producto, extrae: nombre del producto, precio (número), moneda y SKU.

        **Formato de Salida Obligatorio (solo el JSON):**
        {{
          "pii_encontrada": [{{ "tipo": "...", "valor": "...", "contexto": "..." }}],
          "documentos_encontrados": [{{ "tipo_archivo": "...", "url": "...", "texto_enlace": "..." }}],
          "datos_producto": {{ "producto_nombre": "...", "precio": ..., "moneda": "...", "sku": "..." }}
        }}

        HTML a analizar:
        ```html
        {html_content}
        ```
        """
        
        print(f"🧠 Analizando {url} con el motor de IA...")
        response = model.generate_content(prompt, request_options={'timeout': 120})
        clean_json_response = response.text.strip().replace('```json', '').replace('```', '')
        analysis_result = json.loads(clean_json_response)
        
        if analysis_result.get("pii_encontrada"):
            results["pii_data"].extend(analysis_result["pii_encontrada"])
        if analysis_result.get("documentos_encontrados"):
            results["document_links"].extend(analysis_result["documentos_encontrados"])
        if analysis_result.get("datos_producto") and analysis_result["datos_producto"].get("producto_nombre"):
            results["product_data"].append(analysis_result["datos_producto"])
            
        print("   ✅ Análisis de IA completado.")
        
    except Exception as e:
        print(f"   ❌ Error en el análisis con Gemini para {url}: {e}")
        
    return results

# --- Módulo 3: Orquestador Principal ---

def main():
    """Función principal que orquesta todo el flujo de trabajo de OSINT y auditoría."""
    if not os.getenv("GOOGLE_API_KEY"):
        print("CRÍTICO: La GOOGLE_API_KEY no está configurada en tu archivo .env. Saliendo.")
        return

    start_url = input("Introduce la URL base para la auditoría (ej. http://ejemplo.com): ")
    wordlist_path = input("Introduce la ruta a tu wordlist de directorios (ej. common_dirs.txt): ")
    
    if not start_url.strip() or not wordlist_path.strip():
        print("URL o ruta de wordlist no válida. Saliendo.")
        return

    file_prefix = get_safe_filename_from_url(start_url)
    output_dir = os.path.join("Datos", f"Auditoria_{file_prefix}")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"📂 Directorio de resultados creado en: '{output_dir}/'")

    # --- ETAPA 1: FUERZA BRUTA DE DIRECTORIOS ---
    discovered_dirs = brute_force_directories(start_url, wordlist_path)
    
    # --- ETAPA 2: GUARDADO DE INTELIGENCIA ESTRUCTURAL ---
    if discovered_dirs:
        dir_filename = f"{output_dir}/{file_prefix}_directorios_encontrados.csv"
        pd.DataFrame(discovered_dirs, columns=["URL_Directorio_Encontrado"]).to_csv(dir_filename, index=False, encoding='utf-8-sig')
        print(f"💾 Inteligencia de directorios guardada en '{dir_filename}'")
    else:
        print("⚠️ No se encontraron directorios válidos con la wordlist proporcionada. Se continuará solo con la URL inicial.")
    
    # --- ETAPA 3: RASTREO Y AUDITORÍA PROFUNDA ---
    print("\n--- 🔬 Etapa 3: Iniciando Rastreo y Auditoría Profunda de Contenido ---")
    
    # La cola de URLs a visitar comienza con la URL inicial y todos los directorios encontrados.
    urls_to_visit = {start_url, *discovered_dirs}
    visited_urls = set()
    
    # Listas maestras para recolectar toda la información
    all_pii_data = []
    all_document_links = []
    all_product_data = []
    
    max_pages_to_audit = int(input("¿Cuántas páginas en TOTAL deseas auditar como máximo? (ej. 50): ") or 50)
    
    while urls_to_visit and len(visited_urls) < max_pages_to_audit:
        current_url = urls_to_visit.pop()
        if current_url in visited_urls:
            continue
        
        visited_urls.add(current_url)
        
        response = fetch_content(current_url)
        if not response or 'text/html' not in response.headers.get('Content-Type', ''):
            continue

        # El corazón del proceso: análisis profundo y descubrimiento de nuevos enlaces
        analysis_results = analyze_page_with_gemini(response.text, current_url)
        
        # Añadimos los resultados a las listas maestras, siempre incluyendo la fuente
        for item in analysis_results["pii_data"]: item['fuente_url'] = current_url
        all_pii_data.extend(analysis_results["pii_data"])
        
        for item in analysis_results["document_links"]: item['fuente_url'] = current_url
        all_document_links.extend(analysis_results["document_links"])
        
        for item in analysis_results["product_data"]: item['fuente_url'] = current_url
        all_product_data.extend(analysis_results["product_data"])

        # Descubrimos nuevos enlaces para añadir a la cola
        soup = BeautifulSoup(response.text, 'lxml')
        domain = urlparse(start_url).netloc
        for a_tag in soup.find_all('a', href=True):
            full_url = urljoin(current_url, a_tag['href'])
            if urlparse(full_url).netloc == domain and full_url not in visited_urls:
                urls_to_visit.add(full_url)
        
        time.sleep(1) # Pausa de cortesía

    print("\n--- 🏁 AUDITORÍA COMPLETA 🏁 ---")

    # --- ETAPA 4: ALMACENAMIENTO ORGANIZADO ---
    if all_pii_data:
        filename = f"{output_dir}/{file_prefix}_pii_encontrada.csv"
        pd.DataFrame(all_pii_data).to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 {len(all_pii_data)} registros de PII guardados en '{filename}'")
    if all_document_links:
        filename = f"{output_dir}/{file_prefix}_documentos_encontrados.csv"
        pd.DataFrame(all_document_links).to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 {len(all_document_links)} enlaces a documentos guardados en '{filename}'")
    if all_product_data:
        filename = f"{output_dir}/{file_prefix}_productos_analizados.csv"
        pd.DataFrame(all_product_data).to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 {len(all_product_data)} productos de e-commerce guardados en '{filename}'")
        
    if not any([all_pii_data, all_document_links, all_product_data]):
        print("🤷 No se encontró información estructurada para guardar en esta auditoría.")


if __name__ == "__main__":
    main()