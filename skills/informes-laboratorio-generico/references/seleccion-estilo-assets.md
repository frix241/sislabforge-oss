# Selección de estilo y assets

## Inventario verificable

Desde cualquier directorio, ejecuta:

```sh
python3 "/ruta/a/sislabforge/scripts/labforge.py" inventory --input "/ruta/al/laboratorio/lab.json5" --out "/ruta/al/laboratorio/assets_disponibles.json"
```

Omite `--input` si aún no existe un laboratorio. Lee el JSON resultante; enumera rutas reales, hashes, valores predeterminados y capacidades. No mantengas una lista de supuestos logos, temas o fuentes instaladas.

| Recurso | Selección admitida | Límite |
|---|---|---|
| Plantilla estudiante | `workflow.template`: ruta a un DOCX compatible; nulo usa la incluida | Conservar las cuatro tablas del perfil estudiante |
| Perfil Alacritty | `workflow.capture_profile`: ruta al TOML del laboratorio; nulo usa `assets/terminal/capture.toml` | Cambia solo tamaño, opacidad, padding y colores legibles permitidos |
| Prompt, usuario y shell | fish interactivo y Starship actuales | El perfil no los sustituye ni inventa identidad |
| Marca | La que trae la plantilla elegida | Para otro logo, copia la plantilla y revisa el encabezado |
| Gráficas | Archivos producidos por el código de la práctica | Documentar datos, programa generador, ejes y unidades |
| Vistas de la TUI | Recursos de diseño del programa | No se insertan como evidencia del laboratorio |
| Código MN | `workflow.code_style: "mn-gray"` | Texto editable gris sin marco; solo por defecto para Métodos Numéricos |
| Código de otros cursos | `workflow.code_style: "clean-image"` | Pygments local, estilo limpio tipo Carbon; no requiere silicon ni conexión a carbon.sh |
| Tipografía/colores del informe | Perfil Lab07 implementado en el renderizador | Cambios distintos requieren adaptación y prueba; no basta añadir una clave ignorada |

Para personalizar una captura, copia el TOML incluido a `assets/capture.toml` dentro del laboratorio, modifica únicamente las claves permitidas y selecciona esa ruta en `workflow.capture_profile`. El motor registra el hash del perfil usado; un cambio posterior invalida esa evidencia. El resto de la configuración de Alacritty y Starship se hereda del usuario.

## Registro de decisiones

El registro pertenece al laboratorio, no al código global del motor:

```json
"brief": {
  "style": "lab07-estudiante",
  "detail": "completo, con análisis por ejercicio",
  "template": "incluida",
  "capture": "Alacritty + fish + Starship reales; perfil legible",
  "assets": "usar la marca de la plantilla elegida",
  "outputs": ["docx", "pdf"],
  "decisions_source": "instrucciones del usuario en esta conversación",
  "pending_questions": []
}
```

Estos datos documentan las elecciones; no son interruptores de estilo. Las opciones ejecutables se guardan en `workflow.template` y `workflow.capture_profile`. Si el usuario pidió una personalización aún no soportada, registra qué falta implementar y no afirme que `brief` la aplica automáticamente.

## Preguntas con poco esfuerzo para el usuario

Primero menciona lo que encontraste, luego pregunta por lo desconocido. Ejemplo: «Encontré la plantilla estudiante y un perfil de captura Alacritty. ¿Los usamos o tienes una plantilla propia?»

Si el usuario ya eligió esos recursos, confirma la selección en el registro y continúa. Si aporta otro template, comprueba su compatibilidad antes de redactar todo. La longitud de respuesta exigida por la rúbrica prevalece sobre una preferencia de brevedad; explica ese conflicto y ofrece una versión concisa que siga cubriendo los criterios.

Pregunta por la carpeta del curso cuando no sea deducible. Usa los nombres existentes (p. ej. SO, MN, TO) y guarda práctica, fuentes y entrega juntos dentro de esa carpeta. `workspace.json` selecciona la raíz de los cursos; la carpeta que contiene las herramientas no es el destino del informe.
