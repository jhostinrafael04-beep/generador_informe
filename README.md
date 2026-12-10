# Generador Local de Informes de Laboratorio (v1.1.0)

Aplicacion de escritorio con motor de IA local embebido (`llama-cpp-python` con **Qwen2.5-3B-Instruct GGUF**), OCR (`RapidOCR`), extraccion de fotogramas de video (`OpenCV`), graficas cientificas condicionales (`Matplotlib` + `NumPy`), conexion celular-PC por Wi-Fi o Internet (tunel + QR + PIN), busqueda bibliografica en CrossRef y subida final a Google Drive.

## Etiquetas para tu Plantilla Word (.docx)

Abre tu plantilla en Word y coloca estas etiquetas donde corresponda:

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

### Bloques opcionales para fotos de montaje y graficas condicionales:

```jinja2
{% for item in imagenes %}
{{ item.img }}
{{ item.pie }}
{% endfor %}
