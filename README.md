# Generador Local de Informes de Laboratorio (v1.2.0)

Aplicacion de escritorio con motor de IA local embebido (`llama-cpp-python` con **Qwen2.5-3B-Instruct GGUF**), OCR (`RapidOCR`), extraccion de fotogramas de video (`OpenCV`), graficas cientificas condicionales (`Matplotlib` + `NumPy`), **App Movil instalable (`LabMovil`) con conexion permanente al PC**, busqueda bibliografica en CrossRef y subida final a Google Drive.

## App del Celular Permanente (Sin Enlaces Temporales)

1. Instala **Tailscale** (gratis) en tu PC y en tu celular con la misma cuenta, o configura un dominio fijo en el panel de la app.
   - En tu PC con Tailscale activado puedes ejecutar una sola vez: `tailscale serve 8000` para obtener una direccion HTTPS fija (`https://tu-pc.tailXXXX.ts.net`) que nunca caduca.
2. Escanea una sola vez el codigo QR desde tu celular para abrir `LabMovil` (`/app/movil.html`) y pulsa **Instalar App** (en Android) o **Compartir -> Agregar a inicio** (en iPhone).
3. El icono queda instalado en tu celular con tu direccion y PIN fijos guardados. Si tomas fotos o videos en un laboratorio sin señal, se guardan en la app y se sincronizan al PC apenas tengas conexion.

## Etiquetas para tu Plantilla Word (.docx)

* `{{ tema }}` -> Titulo de la practica.
* `{{ resumen }}` -> Resumen en espanol.
* `{{ palabras_clave }}` -> Palabras clave en espanol.
* `{{ abstract }}` -> Abstract en ingles.
* `{{ keywords }}` -> Keywords en ingles.
* `{{ introduccion }}` -> Seccion de Introduccion.
* `{{ marco_teorico }}` -> Marco Teorico con citas APA reales.
* `{{ desarrollo_experimental }}` -> Materiales y procedimiento experimental.
* `{{ analisis }}` -> Calculos y analisis de resultados.
* `{{ conclusiones }}` -> Conclusiones del laboratorio.
* `{{ preguntas_guia }}` -> Respuestas al cuestionario de la guia.
* `{{ bibliografia }}` -> Referencias bibliograficas en formato APA.

### Bloques opcionales para fotos y graficas condicionales:

```jinja2
{% for item in imagenes %}
{{ item.img }}
{{ item.pie }}
{% endfor %}
