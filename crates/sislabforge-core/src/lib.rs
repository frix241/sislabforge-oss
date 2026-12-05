//! sislabforge-core: data model, loading/saving labs, validation.

use serde::{Deserialize, Serialize};
use std::path::Path;

fn default_true() -> bool {
    true
}
fn default_width() -> f32 {
    15.0
}
fn default_font_size() -> f32 {
    9.0
}
fn default_idioma() -> String {
    "es".into()
}
fn default_nivel() -> u8 {
    1
}
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct LabReport {
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
    #[serde(default)]
    pub meta: Meta,
    #[serde(default)]
    pub portada: Portada,
    #[serde(default)]
    pub secciones: Vec<Seccion>,
    #[serde(default)]
    pub referencias: Vec<String>,
    #[serde(default)]
    pub anexo: Option<Anexo>,
    #[serde(default)]
    pub estilo: Estilo,
    #[serde(default)]
    pub respuestas: Vec<String>,
    #[serde(default)]
    pub retroalimentacion: String,
    #[serde(default)]
    pub workflow: Workflow,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Workflow {
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
    #[serde(default)]
    pub language: String,
    #[serde(default)]
    pub guide: Option<String>,
    #[serde(default)]
    pub template: Option<String>,
    #[serde(default)]
    pub capture_profile: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub capture_finalize: Option<Vec<String>>,
    #[serde(default)]
    pub code_style: Option<String>,
    #[serde(default)]
    pub output_dir: Option<String>,
    #[serde(default)]
    pub brief: serde_json::Value,
    #[serde(default)]
    pub tasks: Vec<Task>,
    #[serde(default)]
    pub coverage: Vec<CoverageItem>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct CommandStep {
    pub command: String,
    #[serde(default = "default_exit_codes")]
    pub expected_exit_codes: Vec<u8>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub interrupt_after: Option<f64>,
}
fn default_exit_codes() -> Vec<u8> { vec![0] }

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Task {
    pub id: String,
    pub command: String,
    #[serde(default)]
    pub steps: Vec<CommandStep>,
    #[serde(default = "default_cwd")]
    pub cwd: String,
    #[serde(default = "default_true")]
    pub capture: bool,
    #[serde(default)]
    pub capture_compilation: bool,
    #[serde(default = "default_true")]
    pub capture_pages: bool,
    #[serde(default = "default_timeout")]
    pub timeout: u64,
    #[serde(default)]
    pub sources: Vec<String>,
    #[serde(default)]
    pub outputs: Vec<String>,
}
fn default_cwd() -> String {
    ".".into()
}
fn default_timeout() -> u64 {
    120
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct CoverageItem {
    pub id: String,
    #[serde(default)]
    pub requirement: String,
    #[serde(default)]
    pub status: String,
    #[serde(default)]
    pub artifacts: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Meta {
    #[serde(flatten)]
    pub extra: serde_json::Map<String, serde_json::Value>,
    #[serde(default)]
    pub titulo: String,
    #[serde(default)]
    pub subtitulo: String,
    #[serde(default)]
    pub lab_numero: String,
    #[serde(default)]
    pub curso: String,
    #[serde(default)]
    pub periodo: String,
    #[serde(default)]
    pub ciclo: String,
    #[serde(default)]
    pub fecha: String,
    #[serde(default)]
    pub hora_entrega: String,
    #[serde(default = "default_idioma")]
    pub idioma: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Portada {
    #[serde(default)]
    pub integrantes: Vec<String>,
    #[serde(default)]
    pub docente: String,
    #[serde(default)]
    pub logo_path: Option<String>,
    #[serde(default)]
    pub codigo_formato: String,
    #[serde(default)]
    pub cui: String,
    #[serde(default)]
    pub grupo: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Seccion {
    #[serde(default)]
    pub id: String,
    #[serde(default)]
    pub titulo: String,
    #[serde(default = "default_nivel")]
    pub nivel: u8,
    #[serde(default)]
    pub page_break: bool,
    #[serde(default)]
    pub bloques: Vec<Bloque>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "tipo", rename_all = "snake_case")]
pub enum Bloque {
    Texto {
        contenido: String,
    },
    Rich {
        partes: Vec<(String, RunFmt)>,
        #[serde(default)]
        align: Option<String>,
        #[serde(default)]
        indent_cm: Option<f32>,
        #[serde(default)]
        hanging_cm: Option<f32>,
    },
    Bullet {
        texto: String,
    },
    Heading {
        texto: String,
        nivel: u8,
    },
    Comandos {
        #[serde(default)]
        path: Option<String>,
        #[serde(default)]
        inline: Option<String>,
        #[serde(default)]
        titulo: String,
    },
    Codigo {
        path: Option<String>,
        inline: Option<String>,
        titulo: String,
        #[serde(default)]
        highlight: Vec<usize>,
        #[serde(default = "default_true")]
        line_numbers: bool,
        #[serde(default)]
        as_image: bool,
        #[serde(default = "default_width")]
        image_width: f32,
    },
    Figura {
        path: String,
        caption: String,
        #[serde(default = "default_width")]
        width_cm: f32,
    },
    Tabla {
        headers: Vec<String>,
        rows: Vec<Vec<String>>,
        #[serde(default)]
        widths: Vec<f32>,
        caption: Option<String>,
        #[serde(default = "default_font_size")]
        font_size: f32,
        #[serde(default)]
        first_col_bold: bool,
    },
    Lista {
        items: Vec<String>,
    },
    Ecuacion {
        latex: String,
        caption: Option<String>,
    },
    Diagrama {
        mermaid: String,
        caption: Option<String>,
    },
    SaltoPagina,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct RunFmt {
    #[serde(default)]
    pub font: Option<String>,
    #[serde(default)]
    pub subscript: bool,
    #[serde(default)]
    pub superscript: bool,
    #[serde(default)]
    pub bold: bool,
    #[serde(default)]
    pub italic: bool,
    #[serde(default)]
    pub size: Option<f32>,
    #[serde(default)]
    pub color: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Anexo {
    pub titulo: String,
    pub estructura: Vec<(String, String)>,
    pub comandos: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct Estilo {
    #[serde(default)]
    pub paleta: Paleta,
    #[serde(default)]
    pub fuentes: Fuentes,
    #[serde(default)]
    pub numeracion: Numeracion,
    #[serde(default)]
    pub referencias_estilo: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Paleta {
    pub granate: String,
    pub granate_claro: String,
    pub fondo_codigo: String,
    pub filas_alternas: String,
    pub bordes: String,
    pub texto: String,
}

impl Default for Paleta {
    fn default() -> Self {
        Self {
            granate: "#7B1E2B".into(),
            granate_claro: "#A63A4A".into(),
            fondo_codigo: "#F6F0F1".into(),
            filas_alternas: "#F7E9EC".into(),
            bordes: "#C08A93".into(),
            texto: "#202020".into(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Fuentes {
    pub cuerpo: String,
    pub codigo: String,
    pub tam_cuerpo: f32,
    pub tam_codigo: f32,
    pub tam_titulo: f32,
}

impl Default for Fuentes {
    fn default() -> Self {
        Self {
            cuerpo: "Calibri".into(),
            codigo: "Consolas".into(),
            tam_cuerpo: 10.5,
            tam_codigo: 8.1,
            tam_titulo: 13.0,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Numeracion {
    pub figura_prefijo: String,
    pub listado_prefijo: String,
    pub tabla_prefijo: String,
    pub reiniciar_por_seccion: bool,
}

impl Default for Numeracion {
    fn default() -> Self {
        Self {
            figura_prefijo: "Figura".into(),
            listado_prefijo: "Listado".into(),
            tabla_prefijo: "Tabla".into(),
            reiniciar_por_seccion: false,
        }
    }
}

impl LabReport {
    pub fn load_json5(path: &Path) -> anyhow::Result<Self> {
        let txt = std::fs::read_to_string(path)?;
        let v: Self = json5::from_str(&txt)?;
        Ok(v)
    }

    pub fn save_json5(&self, path: &Path) -> anyhow::Result<()> {
        let txt = json5::to_string(self)?;
        std::fs::write(path, txt)?;
        Ok(())
    }

    pub fn load_kdl(path: &Path) -> anyhow::Result<Self> {
        // Minimal KDL loader: parse nodes into JSON5 via a simple transform.
        // For MVP, fall back to JSON5 if file ends with .json5/.json
        let txt = std::fs::read_to_string(path)?;
        if path.extension().and_then(|e| e.to_str()) == Some("json5")
            || path.extension().and_then(|e| e.to_str()) == Some("json")
        {
            return Self::load_json5(path);
        }
        // Try KDL -> treat as JSON5-compatible fallback not possible; return error with hint
        // We'll implement a basic KDL-to-struct via kdl crate in a future iteration.
        let _ = txt;
        anyhow::bail!("KDL loading not yet implemented; use .json5 for now")
    }
}

pub fn default_lab() -> LabReport {
    LabReport::default()
}

#[cfg(test)]
mod style_roundtrip_tests {
    use super::{Bloque, Task};
    #[test]
    fn capture_settings_and_command_blocks_survive_tui_roundtrip() {
        let input = serde_json::json!({
            "workflow": {"capture_finalize":["python3", "herramientas/generar.py"], "tasks":[{
                "id":"e03", "command":"./ejercicio03", "capture_compilation":true, "capture_pages":false,
                "steps":[{"command":"./ejercicio03", "interrupt_after":4.0, "expected_exit_codes":[130]}]
            }]},
            "secciones":[{"bloques":[{"tipo":"comandos", "inline":"./ejercicio03", "titulo":"Ejecución"}]}]
        });
        let report: super::LabReport = serde_json::from_value(input).unwrap();
        let output = serde_json::to_value(report).unwrap();
        assert_eq!(output["workflow"]["capture_finalize"][1], "herramientas/generar.py");
        assert_eq!(output["workflow"]["tasks"][0]["capture_compilation"], true);
        assert_eq!(output["workflow"]["tasks"][0]["capture_pages"], false);
        assert_eq!(output["workflow"]["tasks"][0]["steps"][0]["interrupt_after"], 4.0);
        assert_eq!(output["secciones"][0]["bloques"][0]["tipo"], "comandos");
    }
    #[test]
    fn direct_terminal_steps_survive_loading_and_saving() {
        let input = serde_json::json!({"id":"e01", "command":"gcc main.c -o main; and ./main",
            "steps":[{"command":"gcc main.c -o main"},
                     {"command":"timeout 1s ./main", "expected_exit_codes":[124]}]});
        let task: Task = serde_json::from_value(input).unwrap();
        assert_eq!(task.steps[0].expected_exit_codes, vec![0]);
        let output = serde_json::to_value(task).unwrap();
        assert_eq!(output["steps"][1]["expected_exit_codes"][0], 124);
        assert_eq!(output["steps"][0]["command"], "gcc main.c -o main");
    }
    #[test]
    fn rich_math_style_survives_loading_and_saving() {
        let input = serde_json::json!({"tipo":"rich", "align":"center", "indent_cm":0.55,
            "hanging_cm":0.35, "partes":[["x", {"font":"Arial", "size":10.0, "superscript":true}],
                                     ["i", {"subscript":true}]]});
        let block: Bloque = serde_json::from_value(input).unwrap();
        let output = serde_json::to_value(block).unwrap();
        assert_eq!(output["align"], "center");
        assert_eq!(output["partes"][0][1]["superscript"], true);
        assert_eq!(output["partes"][1][1]["subscript"], true);
        assert_eq!(output["partes"][0][1]["font"], "Arial");
        assert!(output["hanging_cm"].as_f64().unwrap() > 0.34);
    }
}
