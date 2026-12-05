# Prompt para cualquier asistente con herramientas

Entrega al asistente este texto, sustituyendo las rutas. Adjunta también los archivos referidos si no puede leer el disco.

```text
Trabaja con SisLabForge para resolver y documentar este laboratorio.
Raíz de SisLabForge: [ruta real]
Guía y rúbrica: [rutas o adjuntos]
Código/datos existentes: [rutas]
Directorio de trabajo y entrega: [ruta]
Preferencias ya decididas: [estilo, plantilla, assets, detalle, capturas, formatos]
Datos de presentación conocidos: [solo los proporcionados por el usuario]

Lee skills/informes-laboratorio-generico/SKILL.md desde la raíz indicada y
las referencias que esa instrucción solicita en cada fase.
Consulta el inventario real antes de ofrecer assets o estilos. Pregunta en un
mensaje breve por las decisiones que falten; no repitas preferencias conocidas.
Resuelve todos los requisitos de la guía, ejecuta y comprueba las soluciones,
y redacta el informe con resultados respaldados por archivos actuales.
Usa Alacritty con fish/Starship reales para las capturas. No inventes usuario,
salidas, gráficos de terminal ni evidencias. Mantén el estilo estudiante de
Lab07 si fue elegido, sin copiar sus valores o cantidad de páginas.
Aplica el perfil de capturas recortadas, escala de letra uniforme y bordes simples
definido en references/estilo-estudiante.md.
Genera DOCX y PDF desde la misma plantilla y revisa sus páginas.
Si falta una capacidad, conserva el trabajo válido y entrega un estado claro
con los archivos reales y lo pendiente. No presentes un borrador como final.
```

Un asistente solo de texto puede ayudar a redactar y producir JSON, pero necesita que una persona o herramienta ejecute, capture y valide. No le atribuyas ejecución por el hecho de que haya escrito comandos. Los nombres DeepSeek, Claude, Gemini, ChatGPT o un modelo local no cambian el contrato de archivos; las capacidades de sus herramientas sí condicionan qué puede verificar.
