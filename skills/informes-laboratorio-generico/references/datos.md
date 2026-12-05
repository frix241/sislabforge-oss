# Contrato de un laboratorio

`lab.json5` admite JSON5 o JSON. El directorio del archivo es la base de las rutas relativas. CLI, TUI y skill consumen el mismo archivo. Para consultar un ejemplo completo, abre `examples/python/lab.json5` en la raíz de SisLabForge.

- `meta`: `titulo`, `curso`, `lab_numero`, `periodo`, `ciclo`, `fecha`, `hora_entrega`, `idioma`.
- `portada`: `integrantes` (lista), `docente`, `cui` y `grupo`. Los dos últimos se completan con datos del usuario si aplican.
- `secciones`: lista de `{id, titulo, bloques}`. Usa los IDs `resueltos`, `propuestos`, `cuestionario`, `conclusiones`. Los temas internos usan bloques heading.
- `referencias`: lista de referencias sin el número, que se añade al generar.
- `retroalimentacion`: texto para la sección correspondiente.
- `anexo`: opcional, con `titulo`, `estructura` (pares ruta/descripción) y `comandos`.
- `workflow`: `language`, `guide`, `template` (opcional, nulo usa la incluida), `tasks`, `coverage`, `output_dir` (por defecto `entrega`, relativo al laboratorio), `code_style` (`mn-gray` o `clean-image`), `capture_profile` (ruta TOML opcional) `image_border` (borde gris fino en las imágenes DOCX; activar con `true`) y `brief` (decisiones del usuario).

## Bloques

```json
{"tipo":"texto","contenido":"Explicación basada en los resultados."}
{"tipo":"heading","texto":"Ejercicio 1","nivel":2}
{"tipo":"codigo","path":"src/ejercicio.py","titulo":"Solución"}
{"tipo":"codigo","inline":"print(2 + 2)","titulo":"Fragmento"}
{"tipo":"figura","path":"evidencias/capturas/e01.png","caption":"Resultado del ejercicio 1.","width_cm":12.4}
{"tipo":"tabla","headers":["Caso","Resultado"],"rows":[["A","4"]],"caption":"Resultados observados"}
{"tipo":"bullet","texto":"Observación"}
{"tipo":"lista","items":["Primer paso","Segundo paso"]}
{"tipo":"rich","partes":[["Resultado. ",{"bold":true}],["Se obtuvo 4.",{}]]}
{"tipo":"ecuacion","latex":"x^2 + y^2 = z^2","caption":"Relación empleada"}
{"tipo":"diagrama","mermaid":"graph LR; A-->B","caption":"Flujo"}
{"tipo":"salto_pagina"}
```

Las tablas calculan anchos cuando no se indican. Las figuras se ajustan al ancho y alto útil. Para capturas, calcula `width_cm` con una sola escala para el conjunto, según [el perfil visual](estilo-estudiante.md#capturas-recortadas-escala-uniforme-y-bordes). El código queda editable y no sustituye la evidencia de ejecución. Los diagramas requieren Mermaid CLI. Las ecuaciones usan notación matemática renderizada; comprueba la compatibilidad antes de cerrar el documento.

El motor `inventory` lista assets disponibles y capacidades. `workflow.capture_profile` se resuelve desde el directorio del laboratorio; el motor conserva su hash como parte de la evidencia. `workflow.brief` documenta preferencias y no aplica cambios visuales por sí mismo.

Los bloques `rich` admiten `align` (`center` o `justify`), `indent_cm` y `hanging_cm`. Cada parte admite `font`, `size`, `bold`, `italic`, `color`, `subscript` y `superscript`; estos datos se conservan al cargar y guardar desde la TUI.

## Actividades y cobertura

```json
"workflow": {
  "language": "Python",
  "guide": "documentos/guia.pdf",
  "template": null,
  "tasks": [{
    "id": "e01",
    "command": "python src/ejercicio.py",
    "cwd": ".",
    "capture": true,
    "timeout": 120,
    "sources": ["src/ejercicio.py"],
    "outputs": ["evidencias/datos/resultado.json"]
  }],
  "coverage": [{
    "id": "ejercicio-1",
    "requirement": "Calcular y explicar el resultado solicitado",
    "status": "done",
    "artifacts": ["src/ejercicio.py", "evidencias/logs/e01.txt", "evidencias/capturas/e01.png"]
  }]
}
```

Cada requisito se deriva de la guía; no uses este ejemplo como lista fija. `sources` permite detectar que el código cambió después de capturar. Declara todos los archivos que influyen en la actividad. `outputs` verifica que se produjeron los resultados esperados. La ejecución genera el manifiesto; el agente no debe fabricar ese archivo.

`tasks[].steps` permite una sesión con varias órdenes nativas; cada elemento contiene `command` y `expected_exit_codes` (por defecto `[0]`). Si existe, determina la ejecución; `command` de la tarea resume la misma secuencia. El manifiesto guarda `observed_steps` con órdenes, códigos reales y duraciones. Véase el ejemplo de [ejecución](ejecucion.md#órdenes-visibles-y-pasos). Estos campos se conservan al guardar desde la TUI.

## Comandos e interrupción del programa

Un bloque `{"tipo":"comandos","titulo":"Ejecución","inline":"./ejercicio02"}` produce texto editable con el marco de MN/Lab07. No cambia el estilo del código fuente. En las tareas, `capture_compilation: true` guarda el paso de compilación antes de continuar; requiere al menos dos pasos. `capture_pages: false` conserva un único resultado visible sin abrir paginadores. Un paso puede declarar `interrupt_after` como número finito positivo para enviar Ctrl+C a la PTY; el programa conserva su comando y argumentos. El manifiesto guarda `interrupt_sent`, `interruption` y `escalated` en ese paso, además del código observado.
