# Verificación local

Instala [las dependencias](install.md) y ejecuta estas comprobaciones desde la raíz del repositorio:

```sh
python -m pip install -r scripts/requirements.txt -r scripts/requirements-mcp.txt
python -m unittest discover -s tests -p test_mcp.py -v
python -m unittest discover -s tests -p test_workflow.py -v
python -m unittest discover -s tests -p test_distribution_layout.py -v
cargo test -p sislabforge-generators
```

El flujo de informes ejecuta tareas locales con `fish`. Las pruebas MCP negocian una conexión stdio real y usan directorios temporales; no necesitan guías privadas ni sesiones gráficas. Las pruebas de distribución arrancan el kit desde un directorio distinto al del repositorio.

Para una comprobación manual, sigue el [inicio rápido](../README.md#quick-start). Abre el DOCX generado y revisa los encabezados, valores, tablas y referencias. Una validación de estructura y evidencias no certifica que las conclusiones del informe sean correctas.
