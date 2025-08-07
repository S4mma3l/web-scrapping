# -*- coding: utf-8 -*-

# Importación de librerías necesarias
import requests  # Para realizar peticiones HTTP a las páginas web.
import pandas as pd  # Para crear y manejar DataFrames y exportar a CSV.
from bs4 import BeautifulSoup  # Para parsear el HTML y extraer información.
import re  # Para usar expresiones regulares en la limpieza de texto.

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
        # Definimos un User-Agent para simular que la petición viene de un navegador.
        # Esto es crucial para evitar ser bloqueado por firewalls de aplicaciones web (WAF).
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Realizamos la petición GET con un tiempo de espera de 10 segundos.
        response = requests.get(url, headers=headers, timeout=10)
        
        # Lanza una excepción si la petición no fue exitosa (códigos 4xx o 5xx).
        response.raise_for_status()
        
        # Devolvemos el contenido de la respuesta.
        print(f"✅ HTML obtenido exitosamente de: {url}")
        return response.text

    except requests.exceptions.RequestException as e:
        # Capturamos cualquier error relacionado con la petición (conexión, timeout, etc.).
        print(f"❌ Error al obtener la URL {url}: {e}")
        return None

def analyze_and_extract(html_content: str, url: str) -> list[dict]:
    """
    Analiza el HTML para encontrar el contenedor principal de contenido y extrae
    la información relevante de él.

    Args:
        html_content (str): El contenido HTML crudo de la página.
        url (str): La URL de origen para asociarla a los datos extraídos.

    Returns:
        list[dict]: Una lista de diccionarios, donde cada diccionario representa
                    un dato extraído (título, párrafo, etc.).
    """
    if not html_content:
        return []

    # Parseamos el HTML usando BeautifulSoup con el parser 'lxml' (muy rápido y robusto).
    soup = BeautifulSoup(html_content, 'lxml')
    
    # Lista para almacenar los datos que vayamos extrayendo.
    extracted_data = []

    # --- Lógica de Análisis Adaptativo: Encontrar el Contenedor Principal ---
    main_content_container = None
    max_text_length = 0

    # Buscamos en etiquetas semánticas que suelen contener el cuerpo principal.
    # También incluimos 'div' como último recurso.
    potential_containers = soup.find_all(['article', 'main', 'div'])
    
    for container in potential_containers:
        # Calculamos la "puntuación" del contenedor basándonos en la longitud total
        # del texto de todos sus párrafos descendientes.
        paragraphs = container.find_all('p', recursive=True) # `recursive=True` es el default, pero lo ponemos para claridad
        current_text_length = sum(len(p.get_text(strip=True)) for p in paragraphs)

        if current_text_length > max_text_length:
            max_text_length = current_text_length
            main_content_container = container
    
    # Si no se encontró un contenedor con párrafos, es posible que estemos en una página
    # sin texto principal o con una estructura muy inusual. Usamos el body como fallback.
    if not main_content_container:
        main_content_container = soup.body
        if not main_content_container:
            print("⚠️ No se pudo encontrar un contenedor de contenido principal ni el body.")
            return [] # No hay nada que procesar
            
    # --- Extracción de Datos Dentro del Contenedor Principal ---
    
    # 1. Título Principal (H1 o H2)
    try:
        # Priorizamos el <h1>, ya que es semánticamente el título principal.
        main_title = main_content_container.find('h1')
        if not main_title:
            # Si no hay <h1>, buscamos el primer <h2> como alternativa.
            main_title = main_content_container.find('h2')
        
        if main_title:
            extracted_data.append({
                'tipo_de_dato': 'Título Principal',
                'contenido': main_title.get_text(strip=True),
                'fuente_url': url
            })
    except Exception as e:
        print(f"ℹ️ No se pudo extraer el título principal. Error: {e}")

    # 2. Encabezados (H2, H3, H4)
    try:
        for header_level in ['h2', 'h3', 'h4']:
            headers = main_content_container.find_all(header_level)
            for header in headers:
                # Limpiamos el texto para evitar espacios extra.
                clean_text = header.get_text(strip=True)
                if clean_text:
                    extracted_data.append({
                        'tipo_de_dato': f'Encabezado {header_level.upper()}',
                        'contenido': clean_text,
                        'fuente_url': url
                    })
    except Exception as e:
        print(f"ℹ️ No se pudo extraer los encabezados. Error: {e}")


    # 3. Párrafos
    try:
        paragraphs = main_content_container.find_all('p')
        for p in paragraphs:
            clean_text = p.get_text(strip=True)
            # Nos aseguramos de que el párrafo tenga contenido sustancial.
            if len(clean_text.split()) > 5: # Ignorar párrafos muy cortos (ej. créditos de fotos)
                extracted_data.append({
                    'tipo_de_dato': 'Párrafo',
                    'contenido': clean_text,
                    'fuente_url': url
                })
    except Exception as e:
        print(f"ℹ️ No se pudo extraer los párrafos. Error: {e}")

    # 4. Listas (Ordenadas y No Ordenadas)
    try:
        lists = main_content_container.find_all(['ul', 'ol'])
        for lst in lists:
            items = [item.get_text(strip=True) for item in lst.find_all('li')]
            # Filtramos items vacíos que a veces aparecen por errores de HTML
            items = [item for item in items if item]
            if items:
                # Unimos todos los elementos de la lista en una sola cadena.
                list_content = "\n".join(f"- {item}" for item in items)
                extracted_data.append({
                    'tipo_de_dato': 'Lista',
                    'contenido': list_content,
                    'fuente_url': url
                })
    except Exception as e:
        print(f"ℹ️ No se pudo extraer las listas. Error: {e}")

    # 5. Enlaces
    try:
        links = main_content_container.find_all('a', href=True)
        for link in links:
            href = link['href']
            text = link.get_text(strip=True)
            # Solo guardamos enlaces con texto visible y que no sean anclas de la misma página
            if text and not href.startswith('#'):
                 # Unimos la URL base con la URL relativa si es necesario
                full_url = requests.compat.urljoin(url, href)
                extracted_data.append({
                    'tipo_de_dato': 'Enlace',
                    'contenido': f"{text} ({full_url})",
                    'fuente_url': url
                })
    except Exception as e:
        print(f"ℹ️ No se pudo extraer los enlaces. Error: {e}")

    print(f"🔬 Análisis completado. Se extrajeron {len(extracted_data)} elementos de datos.")
    return extracted_data

def main():
    """
    Función principal que orquesta el proceso de scraping.
    """
    # Lista de URLs que queremos analizar. Puedes añadir cualquier URL aquí.
    # Ejemplo: un artículo de noticias, un blog de recetas, una página de producto.
    urls_to_scrape = [
        'https://www.xataka.com/robotica-e-ia/da-miedo-verlo-funcionar-asi-nuevo-atlas-boston-dynamics-electrico-agil-que-nunca',
        'https://www.directoalpaladar.com/recetas-de-postres/tarta-de-queso-de-la-vina-receta-original-del-restaurante-de-san-sebastian',
        'https://es.wikipedia.org/wiki/Python'
    ]
    
    # Lista para acumular todos los datos de todas las URLs.
    all_scraped_data = []

    for url in urls_to_scrape:
        print(f"\n--- Procesando URL: {url} ---")
        html = fetch_url(url)
        if html:
            data = analyze_and_extract(html, url)
            all_scraped_data.extend(data)

    # Convertimos la lista de datos a un DataFrame de pandas y lo guardamos.
    if all_scraped_data:
        df = pd.DataFrame(all_scraped_data)
        
        # Guardamos el DataFrame en un archivo CSV.
        output_filename = 'output_scraping_adaptativo.csv'
        df.to_csv(output_filename, index=False, encoding='utf-8-sig')
        
        print(f"\n🎉 ¡Proceso completado! Los datos han sido guardados en '{output_filename}'")
    else:
        print("\n😕 No se pudo extraer ningún dato de las URLs proporcionadas.")

# Punto de entrada del script.
if __name__ == "__main__":
    main()