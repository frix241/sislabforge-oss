# Plugins

Los plugins son scripts externos en `plugins/` o `~/.config/sislabforge/plugins/`.

## Crear un plugin
```bash
mkdir -p plugins
cat > plugins/upper.sh <<'EOF'
#!/usr/bin/env bash
cat | tr 'a-z' 'A-Z'
EOF
chmod +x plugins/upper.sh
```

## Ejecutar
```bash
sislabforge --plugin upper --input lab.json5
```