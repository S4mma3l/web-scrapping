# Suite OSINT v5.0: Auditoría Web Profunda con IA

![Imagen de una red de datos digital con candados de seguridad](https://i.imgur.com/7sA5V1F.png)

Este proyecto es una herramienta avanzada de **Inteligencia de Fuentes Abiertas (OSINT)** y **auditoría de contenido web**, diseñada para realizar un análisis profundo y multifacético de sitios web. La suite combina técnicas de reconocimiento activo, como la fuerza bruta de directorios, con un rastreo web (crawling) y un análisis semántico de contenido impulsado por la IA de Google Gemini.

El objetivo es descubrir y auditar la información expuesta en un sitio web, ya sea pública, oculta o sensible, y presentarla de manera organizada y estructurada.

> 🚨 **ADVERTENCIA ÉTICA Y LEGAL** 🚨
>
> Esta es una herramienta potente con capacidades de reconocimiento activo. Su uso contra sistemas, sitios web o redes sin el **permiso explícito y por escrito** del propietario es **ilegal** en la mayoría de las jurisdicciones y puede ser considerado un ciberataque.
>
> - **Uso autorizado:** Utiliza esta suite exclusivamente para fines educativos en entornos controlados, para programas de Bug Bounty autorizados o para auditar la seguridad y la exposición de datos de **tus propios sitios web**.
> - **Responsabilidad:** Eres el único responsable del uso que le des a esta herramienta. Un gran poder conlleva una gran responsabilidad.

---

## 🚀 Características Principales

Esta suite integra varias capas de análisis en un único flujo de trabajo orquestado:

* **Fuerza Bruta de Directorios:** Utiliza una *wordlist* personalizable para descubrir directorios y subdirectorios no enlazados públicamente, similar a herramientas como DirB o Gobuster.
* **Análisis Semántico con IA:** Emplea el modelo **Gemini 1.5 Flash** para "entender" el contenido de cada página, yendo mucho más allá de la simple extracción de etiquetas HTML.
* **Detección de Información Personal (PII):** El módulo de IA está entrenado para identificar y extraer nombres completos, direcciones de correo electrónico y números de teléfono expuestos en el texto.
* **Descubrimiento de Documentos Sensibles:** Localiza y cataloga enlaces directos a archivos que podrían contener información valiosa o sensible, como:
    * `.pdf` (Informes, manuales)
    * `.xlsx`, `.csv` (Hojas de cálculo, datos)
    * `.docx` (Documentos de texto)
    * `.json` (APIs, configuraciones)
* **Análisis de E-commerce:** Detecta automáticamente las páginas de productos y extrae información estructurada como el nombre del producto, precio, moneda y SKU.
* **Rastreo Web (Crawling):** Navega de forma autónoma a través de los enlaces internos de un sitio para ampliar la superficie de la auditoría.
* **Resultados Organizados:** Guarda toda la información recopilada en múltiples archivos `.csv`, clasificados por tipo de dato y almacenados en una carpeta nombrada dinámicamente según el dominio del objetivo.

---

## 🛠️ Requisitos

Para que la suite funcione correctamente, necesitas tener lo siguiente:

1.  **Python 3.8+**
2.  **Librerías de Python:** Un conjunto de librerías que puedes instalar fácilmente.
3.  **Archivo de Configuración (`.env`):** Un archivo para almacenar de forma segura tu clave de API y otras configuraciones.
4.  **Wordlist de Directorios (`common_dirs.txt`):** Un archivo de texto con una lista de nombres de directorios a probar.

---

## ⚙️ Instalación y Configuración

Sigue estos pasos para poner en marcha la herramienta:

**1. Descarga el Proyecto**

Descarga el archivo `osint_suite_v5.py` y colócalo en una carpeta vacía.

**2. Instala las Dependencias**

Crea un archivo llamado `requirements.txt` en la misma carpeta con el siguiente contenido:

```txt
requests
pandas
beautifulsoup4
lxml
python-dotenv
google-generativeai
```


Luego, abre una terminal en esa carpeta y ejecuta:
Bash
```bash
pip install -r requirements.txt
```
3. Crea tu Archivo de Configuración (.env)

En la misma carpeta, crea un archivo llamado .env y añade tu clave de API de Gemini y el User-Agent que desees.
Fragmento de código

# Clave de API para el servicio de Google Gemini (Obtenla en [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey))

GOOGLE_API_KEY="TU_API_KEY_AQUI"

# User-Agent que el scraper usará para identificarse. Es buena práctica simular un navegador real.
USER_AGENT="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"

4. Crea tu Wordlist (common_dirs.txt)

Crea un archivo llamado common_dirs.txt y llénalo con los nombres de directorios que quieras probar. Empieza con una lista básica como esta:
Plaintext
```txt
admin
login
api
test
dev
backup
uploads
wp-admin
portal
intranet
assets
private
```
ya existen 3 archivos obtenidos de seclists

▶️ Cómo Usarlo

La herramienta se ejecuta de forma interactiva desde la terminal.

    Abre una terminal en la carpeta del proyecto.

    Ejecuta el siguiente comando:
   

    python osint_suite_v5.py
   

    El script te pedirá dos cosas:

        La URL base para la auditoría: (ej. https://ejemplo.com)

        La ruta a tu wordlist: (ej. common_dirs.txt)

    Una vez proporcionados los datos, el script comenzará a trabajar a través de sus diferentes etapas, mostrando el progreso en tiempo real en la consola.

📂 Estructura de Resultados

Al finalizar, el script creará un directorio principal con un nombre basado en el dominio auditado (ej. Auditoria_ejemplo_com). Dentro de esta carpeta, encontrarás los siguientes informes en formato .csv:

    ejemplo_com_directorios_encontrados.csv

        Contenido: Una lista de todas las URLs de directorios y subdirectorios que se encontraron durante la fase de fuerza bruta. Es el mapa de la estructura del sitio.

    ejemplo_com_pii_encontrada.csv

        Contenido: Registros de toda la Información de Identificación Personal (nombres, correos, teléfonos) encontrada, incluyendo el tipo de dato, su valor y la URL de origen.

    ejemplo_com_documentos_encontrados.csv

        Contenido: Un catálogo de todos los enlaces a documentos (.pdf, .xlsx, etc.), detallando el tipo de archivo, la URL directa para su descarga y el texto del enlace.

    ejemplo_com_productos_analizados.csv

        Contenido: Si se auditó un sitio de e-commerce, este archivo contendrá una tabla con los datos de los productos: nombre, precio, moneda, SKU y la URL de la ficha del producto.

⚖️ Descargo de Responsabilidad

El autor de este script no se hace responsable del mal uso de esta herramienta. Fue creada con fines educativos para demostrar conceptos de seguridad informática, OSINT y análisis de datos. Cualquier acción realizada con este software es de tu exclusiva responsabilidad. Actúa siempre de forma ética y legal.