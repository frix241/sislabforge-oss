//! Generate PDF via Typst.

use anyhow::{Context, Result};
use sislabforge_core::LabReport;
use std::path::Path;
use std::process::Command;

pub fn generate_pdf(report: &LabReport, out: &Path) -> Result<()> {
    let mut typ_src = generate_typst_source(report);
    // Make image paths relative (typst resolves relative to source file)
    let tmp_dir = std::env::temp_dir().join("sislabforge_pdf");
    std::fs::create_dir_all(&tmp_dir)?;
    // collect image paths (figuras + codigo as_image)
    let mut img_paths = Vec::new();
    for sec in &report.secciones {
        for b in &sec.bloques {
            match b {
                sislabforge_core::Bloque::Figura { path, .. } => img_paths.push(path.clone()),
                sislabforge_core::Bloque::Codigo { path, as_image, .. } if *as_image => {
                    if let Some(p) = path { img_paths.push(p.clone()); }
                }
                _ => {}
            }
        }
    }
    for path in &img_paths {
        let p = std::path::Path::new(path);
        if p.exists() {
            let name = p.file_name().unwrap().to_string_lossy().to_string();
            let _ = std::fs::copy(p, tmp_dir.join(&name));
            typ_src = typ_src.replace(path, &name);
        }
    }
    let tmp = tmp_dir.join("report.typ");
    std::fs::write(&tmp, typ_src).context("write typ")?;
    let abs_out = if out.is_absolute() { out.to_path_buf() } else { std::env::current_dir().unwrap_or_default().join(out) };
    let status = Command::new("typst")
        .arg("compile")
        .arg(&tmp)
        .arg(&abs_out)
        .current_dir(&tmp_dir)
        .status()
        .context("run typst")?;
    if !status.success() {
        anyhow::bail!("typst failed");
    }
    Ok(())
}

fn esc(s: &str) -> String {
    s.replace('\\', "\\\\")
     .replace('#', "\\#")
     .replace('$', "\\$")
     .replace('*', "\\*")
     .replace('_', "\\_")
     .replace('@', "\\@")
     .replace('<', "\\<")
     .replace('>', "\\>")
}

pub fn generate_typst_source(report: &LabReport) -> String {
    let mut s = String::new();
    s.push_str("#set page(paper: \"a4\", margin: (x: 1.905cm, y: 2.54cm))\n");
    s.push_str("#set text(font: \"Liberation Sans\", size: 10.5pt)\n");
    s.push_str(&format!("#align(center)[#text(size: 18pt, weight: \"bold\", fill: rgb(\"{}\"))[INFORME DE LABORATORIO]]\n", report.estilo.paleta.granate));
    s.push_str(&format!("#align(center)[#text(size: 12pt, style: \"italic\", fill: rgb(\"#595959\"))[(formato docente — solucionario)]]\n"));
    s.push_str(&format!("#align(center)[#text(size: 12.5pt, weight: \"bold\", fill: rgb(\"{}\"))[Laboratorio N.° {} · {}]]\n\n", report.estilo.paleta.granate_claro, esc(&report.meta.lab_numero), esc(&report.meta.titulo)));
    // info table
    s.push_str("#table(columns: (auto, 1fr), stroke: 0.5pt + rgb(\"#808080\"),\n");
    s.push_str(&format!("  [Asignatura], [{}],\n", esc(&report.meta.curso)));
    s.push_str(&format!("  [Tema], [{}],\n", esc(&report.meta.titulo)));
    s.push_str(&format!("  [Laboratorio], [{}],\n", esc(&report.meta.lab_numero)));
    s.push_str(&format!("  [Periodo], [{}],\n", esc(&report.meta.periodo)));
    s.push_str(&format!("  [Fecha], [{}],\n", esc(&report.meta.fecha)));
    s.push_str(")\n\n");
    for sec in &report.secciones {
        s.push_str(&format!("= {}\n\n", esc(&sec.titulo)));
        for b in &sec.bloques {
            match b {
                sislabforge_core::Bloque::Texto { contenido } => {
                    s.push_str(&format!("{}\n\n", esc(contenido)));
                }
                sislabforge_core::Bloque::Bullet { texto } => {
                    s.push_str(&format!("- {}\n", esc(texto)));
                }
                sislabforge_core::Bloque::Comandos { path, inline, titulo } => {
                    let source = if let Some(p) = path { std::fs::read_to_string(p).unwrap_or_default() } else { inline.clone().unwrap_or_default() };
                    s.push_str(&format!("*{}*\n\n```\n{}\n```\n\n", esc(titulo), source));
                }
                sislabforge_core::Bloque::Codigo { path, inline, titulo, highlight, line_numbers, as_image, .. } => {
                    s.push_str(&format!("*Listado. {}*\n\n", esc(titulo)));
                    if *as_image {
                        let src = if let Some(p) = path { std::fs::read_to_string(p).unwrap_or_default() } else { inline.clone().unwrap_or_default() };
                        let tmp = std::env::temp_dir().join("sislabforge_pdf");
                        let _ = std::fs::create_dir_all(&tmp);
                        let safe_name: String = titulo.chars().map(|c| if c.is_alphanumeric() { c } else { '_' }).collect();
                        let imgname = format!("code_{}.png", safe_name);
                        let imgpath = tmp.join(&imgname);
                        let mut opts = sislabforge_capture::silicon::SiliconOpts::default();
                        opts.highlight = highlight.clone();
                        opts.line_numbers = *line_numbers;
                        let is_file = path.is_some() && inline.is_none();
                        let input = if is_file { path.clone().unwrap() } else { src };
                        let _ = sislabforge_capture::silicon::render_code(&input, is_file, &imgpath, &opts);
                        s.push_str(&format!("#image(\"{}\", width: 80%)\n\n", imgname));
                    } else {
                        let src = if let Some(p) = path { std::fs::read_to_string(p).unwrap_or_default() } else { inline.clone().unwrap_or_default() };
                        s.push_str("```\n");
                        s.push_str(&src);
                        s.push_str("\n```\n\n");
                    }
                }
                sislabforge_core::Bloque::Figura { path, caption, .. } => {
                    s.push_str(&format!("#image(\"{}\", width: 80%)\n", path));
                    s.push_str(&format!("_Figura. {}_\n\n", esc(caption)));
                }
                sislabforge_core::Bloque::Tabla { headers, rows, caption, .. } => {
                    if let Some(c) = caption { s.push_str(&format!("*Tabla. {}*\n\n", esc(c))); }
                    s.push_str("#table(\n");
                    s.push_str(&format!("  columns: {},\n", headers.len()));
                    for h in headers { s.push_str(&format!("  [*{}*],\n", esc(h))); }
                    for row in rows { for v in row { s.push_str(&format!("  [{}],\n", esc(v))); } }
                    s.push_str(")\n\n");
                }
                sislabforge_core::Bloque::Heading { texto, .. } => {
                    s.push_str(&format!("== {}\n\n", esc(texto)));
                }
                sislabforge_core::Bloque::Ecuacion { latex, caption } => {
                    let tmp = std::env::temp_dir().join("sislabforge_pdf");
                    let _ = std::fs::create_dir_all(&tmp);
                    let imgname = "math.png";
                    if sislabforge_capture::math::render_math(latex, &tmp.join(imgname)).is_ok() {
                        s.push_str(&format!("#image(\"{}\", width: 50%)\n", imgname));
                    } else {
                        s.push_str(&format!("$ {} $\n", latex));
                    }
                    if let Some(c) = caption { s.push_str(&format!("_{}_\n\n", esc(c))); } else { s.push_str("\n"); }
                }
                sislabforge_core::Bloque::Diagrama { mermaid, caption } => {
                    let tmp = std::env::temp_dir().join("sislabforge_pdf");
                    let _ = std::fs::create_dir_all(&tmp);
                    let imgname = "diagram.png";
                    if sislabforge_capture::diagram::render_mermaid(mermaid, &tmp.join(imgname)).is_ok() {
                        s.push_str(&format!("#image(\"{}\", width: 80%)\n", imgname));
                    } else {
                        s.push_str("(diagrama mermaid: requiere mmdc)\n");
                    }
                    if let Some(c) = caption { s.push_str(&format!("_{}_\n\n", esc(c))); } else { s.push_str("\n"); }
                }
                _ => {}
            }
        }
    }
    // referencias
    let (_, _, _, refs, _) = crate::labels(&report.meta.idioma);
    s.push_str(&format!("= {}\n\n", refs));
    for (i, r) in report.referencias.iter().enumerate() {
        s.push_str(&format!("[{}] {}\n", i + 1, esc(r)));
    }
    s
}