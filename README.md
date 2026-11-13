# Generador Local de Informes de Laboratorio

Sistema cliente-servidor 100% local impulsado por Ollama (`llama3` y `moondream`), EasyOCR y búsqueda bibliográfica en CrossRef, integrado con el ecosistema `.panal/`.

## Etiquetas para tu Plantilla Word (.docx)
Abre tu plantilla original en Microsoft Word y escribe estas etiquetas exactamente así en las zonas donde deseas que aparezca cada sección (con la fuente y alineación que ya tenga tu plantilla):

* `{{ tema }}` -> Título de la práctica.
* `{{ introduccion }}` -> Sección de Introducción.
* `{{ marco_teorico }}` -> Marco Teórico con citas en formato APA.
* `{{ analisis }}` -> Análisis de resultados y observaciones.
* `{{ conclusiones }}` -> Conclusiones del laboratorio.
* `{{ bibliografia }}` -> Lista de referencias bibliográficas reales.

### Etiqueta opcional para insertar las fotos de los montajes:
Si deseas que las fotografías tomadas en el laboratorio se inserten automáticamente con su descripción debajo, pega este bloque en la sección de anexos o resultados de tu Word:

```jinja2
{% for item in imagenes %}
{{ item.img }}
{{ item.pie }}
{% endfor %}
```

## Requisitos en tu PC
1. Tener **Ollama** instalado y ejecutándose con los modelos `llama3` y `moondream` descargados.
2. Tener **LibreOffice** instalado en Windows para convertir los informes a PDF sin perder el formato.
