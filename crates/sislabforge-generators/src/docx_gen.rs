//! Generate DOCX using docx-rs with granate styling.

use anyhow::{Context, Result};
use docx_rs::*;
use sislabforge_core::{Bloque, LabReport};
use std::fs::File;
use std::path::Path;

fn hex(s: &str) -> String { s.trim_start_matches('#').to_string() }

pub fn generate_docx(report: &LabReport, out: &Path) -> Result<()> {
    let mut doc = Docx::new();

    // Title
    let mut p = Paragraph::new();
    let mut r = Run::new().add_text("INFORME DE LABORATORIO");
    r = r.size(18 * 2);
    r = r.bold();
    r = r.color(&hex(&report.estilo.paleta.granate));
    p = p.add_run(r);
    p = p.align(AlignmentType::Center);
    doc = doc.add_paragraph(p);

    let mut p = Paragraph::new();
    let mut r = Run::new().add_text("(formato docente — solucionario)");
    r = r.italic();
    r = r.size(12 * 2);
    r = r.color("595959");
    p = p.add_run(r);
    p = p.align(AlignmentType::Center);
    doc = doc.add_paragraph(p);

    let mut p = Paragraph::new();
    let mut r = Run::new().add_text(&format!("Laboratorio N.° {} · {}", report.meta.lab_numero, report.meta.titulo));
    r = r.bold();
    r = r.size(12 * 2 + 1);
    r = r.color(&hex(&report.estilo.paleta.granate_claro));
    p = p.add_run(r);
    p = p.align(AlignmentType::Center);
    doc = doc.add_paragraph(p);

    // Info table
    let mut cells: Vec<TableCell> = vec![];
    let mut hdr_cell = TableCell::new().add_paragraph(Paragraph::new().add_run(Run::new().add_text("INFORMACIÓN BÁSICA").bold().color("FFFFFF").size(11*2)));
    hdr_cell = hdr_cell.shading(Shading::new().fill(&hex(&report.estilo.paleta.granate)));
    cells.push(hdr_cell);
    // make single cell span? Keep as 1 col header
    let mut table = Table::new(vec![]);
    table = table.add_row(TableRow::new(vec![cells.pop().unwrap()]));

    let info_rows = [
        ("Asignatura", report.meta.curso.clone()),
        ("Tema", report.meta.titulo.clone()),
        ("Laboratorio", report.meta.lab_numero.clone()),
        ("Periodo", report.meta.periodo.clone()),
        ("Ciclo", report.meta.ciclo.clone()),
        ("Fecha", report.meta.fecha.clone()),
        ("Entrega", report.meta.hora_entrega.clone()),
    ];
    for (k, v) in info_rows {
        let c1 = TableCell::new().add_paragraph(Paragraph::new().add_run(Run::new().add_text(k).bold()))
            .shading(Shading::new().fill(&hex(&report.estilo.paleta.filas_alternas)));
        let c2 = TableCell::new().add_paragraph(Paragraph::new().add_run(Run::new().add_text(&v)));
        table = table.add_row(TableRow::new(vec![c1, c2]));
    }
    // integrantes
    {
        let mut c = TableCell::new();
        c = c.add_paragraph(Paragraph::new().add_run(Run::new().add_text("Integrantes").bold()));
        for n in &report.portada.integrantes {
            c = c.add_paragraph(Paragraph::new().add_run(Run::new().add_text(n)));
        }
        table = table.add_row(TableRow::new(vec![c]));
    }
    // docente
    {
        let mut c = TableCell::new();
        c = c.add_paragraph(Paragraph::new().add_run(Run::new().add_text("Docente").bold()));
        c = c.add_paragraph(Paragraph::new().add_run(Run::new().add_text(&report.portada.docente)));
        table = table.add_row(TableRow::new(vec![c]));
    }
    doc = doc.add_table(table);

    doc = doc.add_paragraph(Paragraph::new().add_run(Run::new().add_break(BreakType::Page)));

    for sec in &report.secciones {
        // section title bar
        let mut p = Paragraph::new();
        let mut r = Run::new().add_text(&sec.titulo);
        r = r.bold();
        r = r.size((report.estilo.fuentes.tam_titulo * 2.0) as usize);
        r = r.color("FFFFFF");
        p = p.add_run(r);
        if sec.page_break {
            p = p.page_break_before(true);
        }
        let mut cell = TableCell::new().add_paragraph(p);
        cell = cell.shading(Shading::new().fill(&hex(&report.estilo.paleta.granate)));
        let mut t = Table::new(vec![]);
        t = t.add_row(TableRow::new(vec![cell]));
        doc = doc.add_table(t);

        for bloque in &sec.bloques {
            match bloque {
                Bloque::Texto { contenido } => {
                    let mut p = Paragraph::new();
                    let mut r = Run::new().add_text(contenido);
                    r = r.size((report.estilo.fuentes.tam_cuerpo * 2.0) as usize);
                    p = p.add_run(r);
                    p = p.align(AlignmentType::Justified);
                    doc = doc.add_paragraph(p);
                }
                Bloque::Heading { texto, nivel } => {
                    let mut p = Paragraph::new();
                    let mut r = Run::new().add_text(texto);
                    r = r.bold();
                    let sz = if *nivel == 1 { report.estilo.fuentes.tam_titulo } else { 11.5 };
                    r = r.size((sz * 2.0) as usize);
                    let color = if *nivel == 1 { &report.estilo.paleta.granate } else { &report.estilo.paleta.granate_claro };
                    r = r.color(&hex(color));
                    p = p.add_run(r);
                    doc = doc.add_paragraph(p);
                }
                Bloque::Bullet { texto } => {
                    let mut p = Paragraph::new();
                    let mut r = Run::new().add_text(&format!("•  {}", texto));
                    r = r.size((report.estilo.fuentes.tam_cuerpo * 2.0) as usize);
                    p = p.add_run(r);
                    p = p.indent(Some(720), None, None, None);
                    doc = doc.add_paragraph(p);
                }
                Bloque::Comandos { path, inline, titulo } => {
                    let source = if let Some(p) = path { std::fs::read_to_string(p)? } else { inline.clone().unwrap_or_default() };
                    doc = doc.add_paragraph(Paragraph::new().add_run(Run::new().add_text(titulo).bold()));
                    for line in source.lines() {
                        doc = doc.add_paragraph(Paragraph::new().add_run(Run::new().add_text(line).fonts(RunFonts::new().ascii("Courier New")).size(15)));
                    }
                }
                Bloque::Codigo { path, inline, titulo, highlight, line_numbers, as_image, image_width, .. } => {
                    if *as_image {
                        // Render with silicon to temp file
                        let src = if let Some(p) = path {
                            std::fs::read_to_string(p).unwrap_or_default()
                        } else {
                            inline.clone().unwrap_or_default()
                        };
                        let tmp = std::env::temp_dir().join(format!("sislabforge_code_{}.png", titulo.replace(' ', "_")));
                        let mut opts = sislabforge_capture::silicon::SiliconOpts::default();
                        opts.highlight = highlight.clone();
                        opts.line_numbers = *line_numbers;
                        let is_file = path.is_some() && inline.is_none();
                        let input = if is_file { path.clone().unwrap() } else { src.clone() };
                        let _ = sislabforge_capture::silicon::render_code(&input, is_file, &tmp, &opts);
                        // caption
                        let mut p = Paragraph::new();
                        let (_, _, lst, _, _) = crate::labels(&report.meta.idioma);
                    let mut r = Run::new().add_text(&format!("{}. {}", lst, titulo));
                        r = r.italic();
                        r = r.size(8 * 2 + 1);
                        r = r.color("595959");
                        p = p.add_run(r);
                        doc = doc.add_paragraph(p);
                        // image
                        let mut p = Paragraph::new();
                        p = p.align(AlignmentType::Center);
                        if let Ok(bytes) = std::fs::read(&tmp) {
                            let pic = Pic::new(&bytes);
                            let r = Run::new().add_image(pic);
                            p = p.add_run(r);
                        }
                        doc = doc.add_paragraph(p);
                    } else {
                        let mut p = Paragraph::new();
                        let (_, _, lst, _, _) = crate::labels(&report.meta.idioma);
                    let mut r = Run::new().add_text(&format!("{}. {}", lst, titulo));
                        r = r.italic();
                        r = r.size(8 * 2 + 1);
                        r = r.color("595959");
                        p = p.add_run(r);
                        doc = doc.add_paragraph(p);

                        let src = if let Some(p) = path {
                            std::fs::read_to_string(p).unwrap_or_default()
                        } else {
                            inline.clone().unwrap_or_default()
                        };
                        let rf = RunFonts::new().ascii("Consolas").hi_ansi("Consolas").cs("Consolas");
                        for line in src.lines() {
                            let mut p = Paragraph::new();
                            let mut r = Run::new().add_text(if line.is_empty() { " " } else { line });
                            r = r.size((report.estilo.fuentes.tam_codigo * 2.0) as usize);
                            r = r.fonts(rf.clone());
                            p = p.add_run(r);
                            doc = doc.add_paragraph(p);
                        }
                    }
                }
                Bloque::Figura { path, caption, .. } => {
                    let mut p = Paragraph::new();
                    p = p.align(AlignmentType::Center);
                    if let Ok(bytes) = std::fs::read(path) {
                        let pic = Pic::new(&bytes);
                        let r = Run::new().add_image(pic);
                        p = p.add_run(r);
                    }
                    doc = doc.add_paragraph(p);
                    let mut cap = Paragraph::new();
                    let (fig, _, _, _, _) = crate::labels(&report.meta.idioma);
                    let mut r = Run::new().add_text(&format!("{}. {}", fig, caption));
                    r = r.italic();
                    r = r.size(8 * 2 + 6);
                    r = r.color("595959");
                    cap = cap.add_run(r);
                    cap = cap.align(AlignmentType::Center);
                    doc = doc.add_paragraph(cap);
                }
                Bloque::Tabla { headers, rows, caption, font_size, .. } => {
                    if let Some(c) = caption {
                        let mut p = Paragraph::new();
                        let (_, tab, _, _, _) = crate::labels(&report.meta.idioma);
                        let mut r = Run::new().add_text(&format!("{}. {}", tab, c));
                        r = r.italic();
                        r = r.bold();
                        r = r.size(8 * 2 + 2);
                        r = r.color("595959");
                        p = p.add_run(r);
                        doc = doc.add_paragraph(p);
                    }
                    let mut table = Table::new(vec![]);
                    // header
                    let mut hcells = Vec::new();
                    for h in headers {
                        let mut cell = TableCell::new().add_paragraph(
                            Paragraph::new().add_run(Run::new().add_text(h).bold().color("FFFFFF").size((*font_size * 2.0) as usize))
                        );
                        cell = cell.shading(Shading::new().fill(&hex(&report.estilo.paleta.granate)));
                        hcells.push(cell);
                    }
                    table = table.add_row(TableRow::new(hcells));
                    for (i, row) in rows.iter().enumerate() {
                        let mut rcells = Vec::new();
                        for v in row {
                            let mut cell = TableCell::new().add_paragraph(
                                Paragraph::new().add_run(Run::new().add_text(v).bold().size((*font_size * 2.0) as usize))
                            );
                            if i % 2 == 1 {
                                cell = cell.shading(Shading::new().fill(&hex(&report.estilo.paleta.filas_alternas)));
                            }
                            rcells.push(cell);
                        }
                        table = table.add_row(TableRow::new(rcells));
                    }
                    doc = doc.add_table(table);
                }
                Bloque::Ecuacion { latex, caption } => {
                    let tmp = std::env::temp_dir().join("sislabforge_math.png");
                    let _ = sislabforge_capture::math::render_math(latex, &tmp);
                    let mut p = Paragraph::new();
                    p = p.align(AlignmentType::Center);
                    if let Ok(bytes) = std::fs::read(&tmp) {
                        let pic = Pic::new(&bytes);
                        p = p.add_run(Run::new().add_image(pic));
                    }
                    doc = doc.add_paragraph(p);
                    if let Some(c) = caption {
                        let mut cap = Paragraph::new();
                        let mut r = Run::new().add_text(c);
                        r = r.italic(); r = r.size(8 * 2 + 6); r = r.color("595959");
                        cap = cap.add_run(r); cap = cap.align(AlignmentType::Center);
                        doc = doc.add_paragraph(cap);
                    }
                }
                Bloque::Diagrama { mermaid, caption } => {
                    let tmp = std::env::temp_dir().join("sislabforge_diagram.png");
                    let _ = sislabforge_capture::diagram::render_mermaid(mermaid, &tmp);
                    let mut p = Paragraph::new();
                    p = p.align(AlignmentType::Center);
                    if let Ok(bytes) = std::fs::read(&tmp) {
                        let pic = Pic::new(&bytes);
                        p = p.add_run(Run::new().add_image(pic));
                    }
                    doc = doc.add_paragraph(p);
                    if let Some(c) = caption {
                        let mut cap = Paragraph::new();
                        let mut r = Run::new().add_text(c);
                        r = r.italic(); r = r.size(8 * 2 + 6); r = r.color("595959");
                        cap = cap.add_run(r); cap = cap.align(AlignmentType::Center);
                        doc = doc.add_paragraph(cap);
                    }
                }
                Bloque::SaltoPagina => {
                    doc = doc.add_paragraph(Paragraph::new().add_run(Run::new().add_break(BreakType::Page)));
                }
                _ => {}
            }
        }
    }

    // Respuestas del cuestionario (si existen)
    if !report.respuestas.is_empty() {
        let mut h = Paragraph::new();
        let mut r = Run::new().add_text("Respuestas del cuestionario");
        r = r.bold(); r = r.size((report.estilo.fuentes.tam_titulo * 2.0) as usize); r = r.color(&hex(&report.estilo.paleta.granate));
        h = h.add_run(r);
        doc = doc.add_paragraph(h);
        for (i, ans) in report.respuestas.iter().enumerate() {
            if !ans.trim().is_empty() {
                let mut p = Paragraph::new();
                let mut r = Run::new().add_text(&format!("R{}. {}", i + 1, ans));
                r = r.size((report.estilo.fuentes.tam_cuerpo * 2.0) as usize);
                p = p.add_run(r);
                doc = doc.add_paragraph(p);
            }
        }
    }
    // Referencias
    doc = doc.add_paragraph(Paragraph::new().add_run(Run::new().add_break(BreakType::Page)));
    let mut p = Paragraph::new();
    let (_, _, _, refs, _) = crate::labels(&report.meta.idioma);
    let mut r = Run::new().add_text(refs);
    r = r.bold();
    r = r.size((report.estilo.fuentes.tam_titulo * 2.0) as usize);
    r = r.color(&hex(&report.estilo.paleta.granate));
    p = p.add_run(r);
    doc = doc.add_paragraph(p);
    for (i, ref_) in report.referencias.iter().enumerate() {
        let mut p = Paragraph::new();
        let mut r = Run::new().add_text(&format!("[{}] {}", i + 1, ref_));
        r = r.size((9.3 * 2.0) as usize);
        p = p.add_run(r);
        doc = doc.add_paragraph(p);
    }

    if let Some(anexo) = &report.anexo {
        doc = doc.add_paragraph(Paragraph::new().add_run(Run::new().add_break(BreakType::Page)));
        let mut p = Paragraph::new();
        let mut r = Run::new().add_text(&anexo.titulo);
        r = r.bold();
        r = r.size((report.estilo.fuentes.tam_titulo * 2.0) as usize);
        r = r.color(&hex(&report.estilo.paleta.granate));
        p = p.add_run(r);
        doc = doc.add_paragraph(p);
        let mut table = Table::new(vec![]);
        let mut hcells = Vec::new();
        for h in ["Ruta", "Contenido"] {
            let mut cell = TableCell::new().add_paragraph(Paragraph::new().add_run(Run::new().add_text(h).bold().color("FFFFFF")));
            cell = cell.shading(Shading::new().fill(&hex(&report.estilo.paleta.granate)));
            hcells.push(cell);
        }
        table = table.add_row(TableRow::new(hcells));
        for (r_, c_) in &anexo.estructura {
            let row = TableRow::new(vec![
                TableCell::new().add_paragraph(Paragraph::new().add_run(Run::new().add_text(r_).bold())),
                TableCell::new().add_paragraph(Paragraph::new().add_run(Run::new().add_text(c_))),
            ]);
            table = table.add_row(row);
        }
        doc = doc.add_table(table);
        if !anexo.comandos.is_empty() {
            for line in anexo.comandos.lines() {
                let mut p = Paragraph::new();
                let mut r = Run::new().add_text(if line.is_empty() { " " } else { line });
                r = r.size((report.estilo.fuentes.tam_codigo * 2.0) as usize);
                r = r.fonts(RunFonts::new().ascii("Consolas").hi_ansi("Consolas").cs("Consolas"));
                p = p.add_run(r);
                doc = doc.add_paragraph(p);
            }
        }
    }

    let file = File::create(out).context("create output file")?;
    doc.build().pack(file).context("pack docx")?;
    Ok(())
}