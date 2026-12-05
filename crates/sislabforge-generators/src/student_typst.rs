//! Student-style Typst source and PDF renderer. Kept separate from the legacy DOCX generator.
use anyhow::{Context, Result};
use sislabforge_core::{Bloque, LabReport};
use std::path::Path;
use std::process::Command;

const TEMPLATE: &str = include_str!("../../../assets/templates/estudiante.typ");
const LOGO: &[u8] = include_bytes!("../../../assets/brand/sislabforge.png");

fn typst_string(value: &str) -> String {
    value.replace('\\', "\\\\").replace('"', "\\\"").replace('\n', "\\n")
}
fn content(value: &str) -> String { format!("#report-text(\"{}\")", typst_string(value)) }
fn report_paragraph(value: &str) -> String {
    let trimmed = value.trim_start();
    if ["Ejercicio ", "Enunciado", "Pregunta "].iter().any(|prefix| trimmed.starts_with(prefix)) {
        return format!("#strong[#report-text(\"{}\")]", typst_string(value));
    }
    let mut rendered = String::new();
    let mut rest = value;
    while let Some((index, label)) = ["Explicación.", "Resultado."].iter()
        .filter_map(|label| rest.find(label).map(|index| (index, *label)))
        .min_by_key(|(index, _)| *index) {
        rendered.push_str(&content(&rest[..index]));
        rendered.push_str(&format!("#strong[#report-text(\"{}\")]", typst_string(label)));
        rest = &rest[index + label.len()..];
    }
    rendered.push_str(&content(rest));
    rendered
}
fn local_image(value: &str, base: &Path, out_dir: &Path) -> Result<String> {
    let source = { let p = Path::new(value); if p.is_absolute() { p.to_path_buf() } else { base.join(p) } };
    let name = source.file_name().context("image path has no filename")?;
    let target = out_dir.join(name);
    if source != target { std::fs::copy(&source, &target).with_context(|| format!("copy image {}", source.display()))?; }
    Ok(typst_string(&target.to_string_lossy()))
}
fn available_font(requested: &str, fallback: &str) -> String {
    let result = Command::new("fc-match").args(["-f", "%{family}", requested]).output();
    let family = result.ok().filter(|o| o.status.success()).map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string()).unwrap_or_default();
    if family.eq_ignore_ascii_case(requested) { requested.to_string() } else {
        eprintln!("Fuente {requested} no disponible; se usará {fallback}. Instala la fuente solicitada y vuelve a generar para obtener coincidencia exacta.");
        fallback.to_string()
    }
}
fn safe_name(value: &str) -> String {
    value.chars().map(|c| if c.is_ascii_alphanumeric() || c == '-' { c } else { '_' }).collect()
}

pub fn generate_source(report: &LabReport, base: &Path, out_dir: &Path) -> Result<String> {
    std::fs::create_dir_all(out_dir)?;
    let logo = "sislabforge.png";
    std::fs::write(out_dir.join(logo), LOGO)?;
    let students = report.portada.integrantes.join("\\\\");
    let report_font = available_font("Times New Roman", "Liberation Serif");
    let code_font = available_font("Courier New", "Liberation Mono");
    let template = TEMPLATE.replace("{{REPORT_FONT}}", &report_font).replace("{{CODE_FONT}}", &code_font);
    let mut out = template;
    out.push_str(&format!(
        "\n#student-cover(\"{}\", \"{}\", \"{}\", \"{}\", \"{}\", \"{}\", \"{}\", \"{}\", \"{}\", \"{}\")\n",
        typst_string(&report.meta.curso), typst_string(&report.meta.titulo), typst_string(&report.meta.lab_numero),
        typst_string(&report.meta.periodo), typst_string(&report.meta.ciclo), typst_string(&report.meta.fecha),
        typst_string(&report.meta.hora_entrega), typst_string(&students), typst_string(&report.portada.docente),
        logo
    ));
    out.push_str("#student-section(\"SOLUCIÓN Y RESULTADOS\")\n");
    for section in &report.secciones {
        if section.page_break { out.push_str("#pagebreak()\n"); }
        out.push_str(&format!("#student-subsection(\"{}\")\n", typst_string(&section.titulo)));
        for block in &section.bloques {
            match block {
                Bloque::Texto { contenido: text } => out.push_str(&format!("{}\n\n", report_paragraph(text))),
                Bloque::Rich { partes, .. } => {
                    out.push('[');
                    for (text, fmt) in partes {
                        if fmt.bold { out.push_str(&format!("#strong[#report-text(\"{}\")]", typst_string(text))); }
                        else if fmt.italic { out.push_str(&format!("#emph[#report-text(\"{}\")]", typst_string(text))); }
                        else { out.push_str(&format!("#report-text(\"{}\")", typst_string(text))); }
                        out.push(' ');
                    }
                    out.push_str("]\n\n");
                }
                Bloque::Bullet { texto } => out.push_str(&format!("- {}\n", content(texto))),
                Bloque::Lista { items } => for item in items { out.push_str(&format!("- {}\n", content(item))); },
                Bloque::Heading { texto, nivel } => out.push_str(&format!("#student-heading({}, \"{}\")\n", nivel, typst_string(texto))),
                Bloque::Comandos { path, inline, titulo } => {
                    let source = if let Some(p) = path { std::fs::read_to_string(base.join(p))? } else { inline.clone().unwrap_or_default() };
                    out.push_str(&format!("#strong[#report-text(\"{}\")]\n#block(stroke: 0.5pt + rgb(\"#D0D0D0\"), width: 100%)[#raw(\"{}\", block: true)]\n\n", typst_string(titulo), typst_string(&source)));
                }
                Bloque::Codigo { path, inline, titulo, highlight, line_numbers, as_image, .. } => {
                    out.push_str(&format!("#emph[#report-text(\"{}\")]\n", typst_string(titulo)));
                    let source = if let Some(p) = path { std::fs::read_to_string(base.join(p)).or_else(|_| std::fs::read_to_string(p)).unwrap_or_default() } else { inline.clone().unwrap_or_default() };
                    if *as_image {
                        let image = out_dir.join(format!("codigo_{}.png", safe_name(titulo)));
                        let mut opts = sislabforge_capture::silicon::SiliconOpts::default();
                        opts.highlight = highlight.clone(); opts.line_numbers = *line_numbers;
                        let is_file = path.is_some() && inline.is_none();
                        let input = if is_file {
                            let source_path = Path::new(path.as_deref().unwrap_or_default());
                            let source_path = if source_path.is_absolute() { source_path.to_path_buf() } else { base.join(source_path) };
                            source_path.to_string_lossy().into_owned()
                        } else { source };
                        sislabforge_capture::silicon::render_code(&input, is_file, &image, &opts).context("render code image for Typst")?;
                        out.push_str(&format!("#align(center)[#image(\"{}\", width: 90%)]\n\n", typst_string(&image.to_string_lossy())));
                    } else {
                        out.push_str("```\n"); out.push_str(&source); out.push_str("\n```\n\n");
                    }
                }
                Bloque::Figura { path, caption, width_cm } => {
                    out.push_str(&format!("#align(center)[#image(\"{}\", width: {}cm)]\n#align(center)[#text(size: 8pt, style: \"italic\")[#report-text(\"{}\")]]\n\n", local_image(path, base, out_dir)?, width_cm, typst_string(caption)));
                }
                Bloque::Tabla { headers, rows, caption, widths, .. } => {
                    if let Some(c) = caption { out.push_str(&format!("#emph[#report-text(\"{}\")]\n", typst_string(c))); }
                    let cols = if widths.len() == headers.len() { widths.iter().map(|w| format!("{}fr", w)).collect::<Vec<_>>().join(", ") } else { vec!["1fr".to_string(); headers.len()].join(", ") };
                    out.push_str(&format!("#table(columns: ({}), stroke: 0.5pt + rgb(\"#BFBFBF\"), inset: 4pt,", cols));
                    for h in headers { out.push_str(&format!(" [#strong[#report-text(\"{}\")]],", typst_string(h))); }
                    for row in rows { for v in row { out.push_str(&format!(" [#report-text(\"{}\")],", typst_string(v))); } }
                    out.push_str(")\n\n");
                }
                Bloque::Ecuacion { latex, caption } => {
                    let math = latex.replace("\\frac{", "frac(").replace("}{", ", ").replace("}", ")").replace("\\cdot", "dot").replace("\\times", "times");
                    out.push_str(&format!("#align(center)[$ {} $]\n", math));
                    if let Some(c) = caption { out.push_str(&format!("#align(center)[#emph[#report-text(\"{}\")]]\n", typst_string(c))); }
                }
                Bloque::Diagrama { mermaid, caption } => {
                    let image = out_dir.join(format!("diagrama_{}.png", safe_name(&section.id)));
                    sislabforge_capture::diagram::render_mermaid(mermaid, &image).context("render diagram for Typst")?;
                    out.push_str(&format!("#align(center)[#image(\"{}\", width: 90%)]\n", typst_string(&image.to_string_lossy())));
                    if let Some(c) = caption { out.push_str(&format!("#align(center)[#emph[#report-text(\"{}\")]]\n", typst_string(c))); }
                }
                Bloque::SaltoPagina => out.push_str("#pagebreak()\n"),
            }
        }
    }
    out.push_str("#student-section(\"RETROALIMENTACIÓN GENERAL\")\n#v(1em)\n");
    out.push_str("#student-section(\"REFERENCIAS Y BIBLIOGRAFÍA\")\n");
    for (i, reference) in report.referencias.iter().enumerate() {
        out.push_str(&format!("[{}] #report-text(\"{}\")\\\n", i + 1, typst_string(reference)));
    }
    if let Some(appendix) = &report.anexo {
        out.push_str(&format!("#student-section(\"{}\")\n", typst_string(&appendix.titulo)));
        for (label, value) in &appendix.estructura { out.push_str(&format!("#strong({}) {}\\\\\n", typst_string(label), typst_string(value))); }
        if !appendix.comandos.is_empty() { out.push_str(&format!("```\n{}\n```\n", appendix.comandos)); }
    }
    Ok(out)
}

pub fn compile_pdf(source: &Path, pdf: &Path) -> Result<()> {
    let status = Command::new("typst").arg("compile").arg(source).arg(pdf).status().context("run typst compile")?;
    if !status.success() { anyhow::bail!("Typst PDF compilation failed"); }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use sislabforge_core::{Meta, Portada, Seccion};

    #[test]
    fn student_template_has_official_labels_and_bolds_prompts() {
        let mut report = LabReport::default();
        report.meta = Meta { titulo: "Prueba".into(), curso: "Sistemas".into(), lab_numero: "08".into(), ..Meta::default() };
        report.portada = Portada { integrantes: vec!["Estudiante".into()], docente: "Docente".into(), ..Portada::default() };
        report.secciones.push(Seccion {
            id: "ejercicios".into(), titulo: "SOLUCIÓN DE EJERCICIOS RESUELTOS".into(),
            bloques: vec![Bloque::Texto { contenido: "Enunciado. Probar el formato.".into() }],
            ..Seccion::default()
        });
        let out = std::env::temp_dir().join(format!("sislabforge-template-test-{}", std::process::id()));
        let src = generate_source(&report, Path::new("."), &out).unwrap();
        assert!(src.contains("INTEGRANTE (s):"));
        assert!(src.contains("DOCENTE(s):"));
        // Times New Roman is preferred when installed; CI may use the fallback.
        assert!(src.contains("#set text(font: \"Times New Roman\"")
            || src.contains("#set text(font: \"Liberation Serif\""));
        assert!(!src.contains("{{REPORT_FONT}}"));
        assert!(src.contains("#strong[#report-text(\"Enunciado. Probar el formato.\")]") );
        assert!(!src.contains("CUI") && !src.contains("GRUPO"));
        let _ = std::fs::remove_dir_all(out);
    }
}
