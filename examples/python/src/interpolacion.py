"""Minimal language adapter demonstration, not a completed university assignment."""
from pathlib import Path
import json

x0, y0, x1, y1, x = 0, 1, 2, 5, 1
value = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
assert value == 3
print(f'Interpolación lineal en x={x}: {value:.1f}')
print('Verificación: el punto medio tiene ordenada 3.0')
output = Path('evidencias/datos/resultado.json')
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps({'x': x, 'value': value}) + '\n')
