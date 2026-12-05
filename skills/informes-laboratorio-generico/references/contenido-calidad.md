# Contenido de un informe sólido

## Patrón por ejercicio

1. **Enunciado literal:** copia el texto de la guía tal cual, con su numeración, datos, restricciones y notas pertinentes. Conserva incluso su redacción y erratas; coloca cualquier aclaración fuera del texto original.
2. **Procedimiento:** método y por qué corresponde al problema. Incluye ecuaciones o pasos solo cuando ayudan a reproducirlo.
3. **Implementación:** código relevante editable o referencia a un archivo entregado. Explica adaptaciones de la guía.
4. **Resultado:** valores observados, unidades, parámetros y versión relevante. Una tabla comparativa evita repetir listados largos.
5. **Evidencia:** captura o gráfica del experimento actual con un pie breve referido al ejercicio y al resultado. La herramienta, el shell, el prompt y la procedencia técnica se registran en los manifiestos; no se incluyen en el pie ni se usa el calificativo «reales».
6. **Análisis:** contrasta con lo esperado, explica la causa de diferencias y acota las conclusiones. No repitas la salida con otras palabras.

Ejemplo de análisis útil: «Con 11 nodos, el residuo nodal fue 1,1×10⁻¹² y el error máximo en la malla fue 2,1×10⁻¹⁰. Pasar por los nodos no asegura precisión entre ellos; ambas medidas se calcularon en `datos/errores.json`.» Esos números son solo un ejemplo de redacción: sustitúyelos por datos verificados de la práctica actual.

## Contenido global

- Resumen: problema, método, resultado principal y alcance; escribir después de comprobar los resultados.
- Objetivos: los de la guía, relacionados con lo que realmente se hizo.
- Fundamento: conceptos necesarios para entender la implementación; citar las fuentes consultadas.
- Metodología: entorno, versiones, entradas, parámetros, procedimiento y criterios de validación.
- Cuestionario: copia cada pregunta literalmente y responde debajo con una explicación directa, fundamento y ejemplo/evidencia cuando corresponda. Cubre todas sus partes. Distingue las observaciones personales aportadas del análisis técnico de los resultados; redacta las explicaciones técnicas solicitadas sin inventar experiencias del estudiante.
- Retroalimentación general: deja el contenido completamente vacío (`retroalimentacion: ""`); conserva el espacio de la plantilla sin párrafos de relleno.
- Conclusiones: responder a los objetivos con resultados concretos, incluyendo limitaciones.
- Bibliografía: fuentes verificadas y citadas. No copiar referencias irrelevantes ni inventar autores, fechas, DOI o enlaces.

## Comprobaciones que evitan prosa convincente pero incorrecta

Distingue algoritmo implementado, representación matemática y forma de evaluación. Por ejemplo, construir coeficientes mediante diferencias divididas y evaluarlos con `polyval` no equivale a evaluar la forma anidada de Newton. La existencia de logaritmos en una expresión tampoco demuestra falta de analiticidad en su dominio.

Distingue error absoluto, relativo, nodal y en malla; indica cómo se calculan. Una diferencia absoluta no debe describirse como relativa. Un test sin fallos no demuestra ausencia universal de errores. Un resultado muy pequeño no se interpreta como cero exacto salvo que la aritmética lo justifique.

No declares una verificación independiente, un benchmark, una prueba visual o una ejecución si no existen sus registros. Revisa también afirmaciones heredadas del informe de referencia; sirve como estilo, no como autoridad técnica.

## Uso eficiente del modelo

Lee las referencias según la fase. Resume la guía en cobertura estructurada y conserva decisiones en `workflow.brief`. Trabaja en grupos de ejercicios del mismo método; reutiliza funciones en lugar de copiar variantes. Extrae métricas a JSON/CSV y usa esos datos como fuente única para tablas y texto. Repite solo las ejecuciones afectadas por cambios.

La extensión la determina la explicación necesaria y la rúbrica. Evita teoría sin relación con la práctica, capturas duplicadas, código completo repetido y párrafos de relleno. Un informe completo puede ser compacto; uno largo puede seguir siendo incompleto.

## Revisión antes de entregar

Compara cada enunciado y pregunta con la guía para comprobar su transcripción literal. Comprueba que cada pregunta tiene su respuesta explicada y que la celda de retroalimentación no contiene texto. Verifica cada requisito de cobertura, cada cifra contra un archivo, cada figura contra su procedencia y cada referencia bibliográfica contra su cita. Inspecciona las páginas del PDF al tamaño de impresión. Declara las comprobaciones realizadas y sus límites. Si el PDF no existe o no pudo revisarse, esa parte permanece pendiente.

## Comandos del ejercicio

Copia las órdenes de la guía con sus argumentos y directorio correspondientes. Muéstralas en bloques `tipo: "comandos"`, con texto editable Courier New, fondo F4F4F4 y borde D0D0D0 de 0,5 pt como MN/Lab07. El control de los programas infinitos se hace mediante Ctrl+C enviado por el coordinador, sin agregar `timeout`, redirecciones ni paginadores al comando del programa. Describe los resultados; conserva duraciones y detalles del coordinador en los registros.
