# Instalación

Para compilar la interfaz en Rust en Linux, instala `pkg-config` y los encabezados de OpenSSL (`libssl-dev` en Debian/Ubuntu). La CLI de Python y MCP no necesitan compilar Rust.

Desde la raíz del proyecto:

```sh
python3 -m pip install -r scripts/requirements.txt
cargo build --release
./target/release/sislabforge
```

`./scripts/install.sh` instala binario, scripts, plantilla y skill en `~/.local`; puedes indicar otro `PREFIX`. La instalación no cambia el shell del sistema ni el aspecto de Alacritty.

Para un venv, define `SISLABFORGE_PYTHON=/ruta/venv/bin/python`. `SISLABFORGE_HOME` permite localizar los recursos fuera de la distribución instalada.

Las capturas requieren Alacritty, fish y Xvfb + xdotool + ImageMagick o Hyprland + grim. La exportación PDF requiere LibreOffice y una sesión que permita sus procesos y recursos locales. Mermaid CLI es opcional para bloques de diagrama.
