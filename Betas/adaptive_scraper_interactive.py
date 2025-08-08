# -*- coding: utf-8 -*-

# --- Importación de librerías ---
import requests  # Para realizar peticiones HTTP.
import pandas as pd  # Para crear y manejar DataFrames y exportar a CSV.
from bs4 import BeautifulSoup  # Para parsear el HTML y extraer información.
import os  # Para acceder a variables de entorno.
from dotenv import load_dotenv  # Para cargar variables desde un archivo .env.

# --- Carga de Variables de Entorno ---
# Carga las variables definidas en el archivo .env en el entorno del script.
# Esto nos permite acceder a ellas usando os.getenv().
load_dotenv()


def fetch_url(url: str) -> str | None:
    """
    Realiza una petición GET a la URL proporcionada para obtener el contenido HTML.

    Args:
        url (str): La URL del sitio web a scrapear.

    Returns:
        str | None: El contenido HTML de la página como una cadena de texto,
                    o None si la petición falla.
    """
    try:
        # Obtenemos el User-Agent desde el archivo .env.
        # Si no se encuentra, usamos una cadena de texto por defecto como fallback.
        user_agent = os.getenv(
            "USER_AGENT", 
            "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
        )
        
        headers = {'User-Agent': user_agent}
        
        print(f"ℹ️  Realizando petición a {url} con User-Agent: '{user_agent[:30]}...'")
        
        # Realizamos la petición GET con un tiempo de espera de 10 segundos.
        response = requests.get(url, headers=headers, timeout=10)
        
        # Lanza una excepción si la petición no fue exitosa (códigos 4xx o 5xx).
        response.raise_for_status()
        
        print(f"✅ HTML obtenido exitosamente.")
        return response.text

    except requests.exceptions.RequestException as e:
        # Capturamos cualquier error relacionado con la petición.
        print(f"❌ Error al obtener la URL {url}: {e}")
        return None

def analyze_and_extract(html_content: str, url: str) -> list[dict]:
    """
    Analiza el HTML para encontrar el contenedor principal de contenido y extrae
    la información relevante de él usando una heurística de densidad de texto.

    Args:
        html_content (str): El contenido HTML crudo de la página.
        url (str): La URL de origen para asociarla a los datos extraídos.

    Returns:
        list[dict]: Una lista de diccionarios con los datos extraídos.
    """
    if not html_content:
        return []

    soup = BeautifulSoup(html_content, 'lxml')
    extracted_data = []

    # --- Lógica de Análisis Adaptativo: Encontrar el Contenedor Principal ---
    main_content_container = None
    max_text_length = 0

    # Iteramos sobre etiquetas semánticas para encontrar el contenedor con más texto.
    for container in soup.find_all(['article', 'main', 'div']):
        paragraphs = container.find_all('p', recursive=True)
        current_text_length = sum(len(p.get_text(strip=True)) for p in paragraphs)

        if current_text_length > max_text_length:
            max_text_length = current_text_length
            main_content_container = container
    
    # Si no se encuentra un contenedor, usamos el <body> como último recurso.
    if not main_content_container:
        main_content_container = soup.body
        if not main_content_container:
            print("⚠️ No se pudo encontrar un contenedor de contenido principal.")
            return []
            
    # --- Extracción de Datos Dentro del Contenedor Principal ---
    
    # Título Principal (H1 o H2)
    main_title = main_content_container.find('h1') or main_content_container.find('h2')
    if main_title:
        extracted_data.append({
            'tipo_de_dato': 'Título Principal',
            'contenido': main_title.get_text(strip=True),
            'fuente_url': url
        })

    # Encabezados (H2, H3, H4)
    for header_tag in ['h2', 'h3', 'h4']:
        for header in main_content_container.find_all(header_tag):
            clean_text = header.get_text(strip=True)
            if clean_text:
                extracted_data.append({
                    'tipo_de_dato': f'Encabezado {header_tag.upper()}',
                    'contenido': clean_text,
                    'fuente_url': url
                })

    # Párrafos (con más de 5 palabras para filtrar ruido)
    for p in main_content_container.find_all('p'):
        clean_text = p.get_text(strip=True)
        if len(clean_text.split()) > 5:
            extracted_data.append({
                'tipo_de_dato': 'Párrafo',
                'contenido': clean_text,
                'fuente_url': url
            })

    # Listas (ul y ol)
    for lst in main_content_container.find_all(['ul', 'ol']):
        items = [item.get_text(strip=True) for item in lst.find_all('li') if item.get_text(strip=True)]
        if items:
            list_content = "\n".join(f"- {item}" for item in items)
            extracted_data.append({
                'tipo_de_dato': 'Lista',
                'contenido': list_content,
                'fuente_url': url
            })

    print(f"🔬 Análisis completado. Se extrajeron {len(extracted_data)} elementos de datos.")
    return extracted_data

def main():
    """
    Función principal que orquesta el proceso de scraping.
    """
    print("--- Scraper Adaptativo Interactivo ---")
    
    # 1. Pedimos la URL al usuario de forma interactiva.
    url_to_scrape = input("Por favor, introduce la URL que deseas analizar y presiona Enter: ")

    if not url_to_scrape.strip():
        print("No se introdujo ninguna URL. Saliendo del programa.")
        return

    print(f"\n--- Procesando URL: {url_to_scrape} ---")
    
    # 2. Obtenemos y analizamos el contenido.
    html = fetch_url(url_to_scrape)
    if html:
        data = analyze_and_extract(html, url_to_scrape)
        
        # 3. Guardamos los resultados en un archivo CSV.
        if data:
            df = pd.DataFrame(data)
            output_filename = 'Datos//output_scraping_interactivo.csv'
            df.to_csv(output_filename, index=False, encoding='utf-8-sig')
            print(f"\n🎉 ¡Proceso completado! Los datos han sido guardados en '{output_filename}'")
        else:
            print("\n😕 No se pudo extraer ningún dato significativo de la URL proporcionada.")

# Punto de entrada del script.
if __name__ == "__main__":
    main()