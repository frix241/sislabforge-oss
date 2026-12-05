//! Generate Markdown, LaTeX, Typst, HTML from a LabReport.

use sislabforge_core::LabReport;

pub fn generate_markdown(r: &LabReport) -> String {
    let mut cover = String::new();
    cover.push_str(&format!("- **ASIGNATURA:** {}\n- **TÍTULO DE LA PRÁCTICA:** {}\n- **NÚMERO DE PRÁCTICA:** {}\n- **AÑO LECTIVO:** {}\n- **NRO. SEMESTRE:** {}\n- **FECHA DE PRESENTACIÓN:** {}\n- **HORA DE PRESENTACIÓN:** {}\n- **INTEGRANTE (s):** {}\n- **DOCENTE(s):** {}\n",
        r.meta.curso, r.meta.titulo, r.meta.lab_numero, r.meta.periodo, r.meta.ciclo,
        r.meta.fecha, r.meta.hora_entrega, r.portada.integrantes.join(", "), r.portada.docente));
    let mut sections = String::new();
    for sec in &r.secciones {
        sections.push_str(&format!("### {}\n\n", sec.titulo));
        for block in &sec.bloques {
            match block {
                sislabforge_core::Bloque::Texto { contenido } => sections.push_str(&format!("{}\n\n", markdown_report_text(contenido))),
                sislabforge_core::Bloque::Rich { partes, .. } => {
                    for (text, fmt) in partes {
                        if fmt.bold { sections.push_str(&format!("**{}**", text)); }
                        else if fmt.italic { sections.push_str(&format!("*{}*", text)); }
                        else { sections.push_str(text); }
                    }
                    sections.push_str("\n\n");
                }
                sislabforge_core::Bloque::Bullet { texto } => sections.push_str(&format!("- {}\n", texto)),
                sislabforge_core::Bloque::Lista { items } => for item in items { sections.push_str(&format!("- {}\n", item)); },
                sislabforge_core::Bloque::Codigo { path, inline, titulo, .. }
                | sislabforge_core::Bloque::Comandos { path, inline, titulo } => {
                    sections.push_str(&format!("**{}**\n\n", titulo));
                    let src = if let Some(p) = path { std::fs::read_to_string(p).unwrap_or_default() } else { inline.clone().unwrap_or_default() };
                    sections.push_str("```\n"); sections.push_str(&src); sections.push_str("\n```\n\n");
                }
                sislabforge_core::Bloque::Figura { path, caption, .. } => sections.push_str(&format!("![{}]({})\n\n*{}*\n\n", caption, path, caption)),
                sislabforge_core::Bloque::Tabla { headers, rows, caption, .. } => {
                    if let Some(caption) = caption { sections.push_str(&format!("*{}*\n\n", caption)); }
                    sections.push_str(&format!("| {} |\n|{}|\n", headers.join(" | "), headers.iter().map(|_| "---").collect::<Vec<_>>().join("|")));
                    for row in rows { sections.push_str(&format!("| {} |\n", row.join(" | "))); }
                    sections.push('\n');
                }
                sislabforge_core::Bloque::Heading { texto, nivel } => sections.push_str(&format!("{} {}\n\n", "#".repeat((*nivel as usize).max(3)), texto)),
                sislabforge_core::Bloque::Ecuacion { latex, caption } => {
                    sections.push_str(&format!("$$\n{}\n$$\n", latex));
                    if let Some(caption) = caption { sections.push_str(&format!("*{}*\n", caption)); }
                }
                sislabforge_core::Bloque::Diagrama { mermaid, caption } => {
                    sections.push_str(&format!("```mermaid\n{}\n```\n", mermaid));
                    if let Some(caption) = caption { sections.push_str(&format!("*{}*\n", caption)); }
                }
                sislabforge_core::Bloque::SaltoPagina => sections.push_str("\\pagebreak\n\n"),
            }
        }
    }
    let references = r.referencias.iter().enumerate().map(|(i, item)| format!("[{}] {}\n", i + 1, item)).collect::<String>();
    let appendix = r.anexo.as_ref().map(|a| {
        let mut s = format!("\n## {}\n\n", a.titulo);
        for (label, value) in &a.estructura { s.push_str(&format!("- **{}:** {}\n", label, value)); }
        if !a.comandos.is_empty() { s.push_str(&format!("\n```\n{}\n```\n", a.comandos)); }
        s
    }).unwrap_or_default();
    include_str!("../../../assets/templates/estudiante.md")
        .replace("{{COVER}}", &cover)
        .replace("{{SECTIONS}}", &sections)
        .replace("{{REFERENCES}}", &references)
        .replace("{{APPENDIX}}", &appendix)
}

pub fn generate_latex(r: &LabReport) -> String {
    let mut s = include_str!("../../../assets/templates/estudiante.tex").to_string();
    // Student-format wordmark and title.
    s.push_str("\\begin{center}\n");
    s.push_str("{\\large\\textcolor{granate}{\\textbf{SisLabForge}}}\\\\[6pt]\n");
    s.push_str("{\\Huge\\textcolor{granate}{\\textbf{INFORME DE LABORATORIO}}}\\\\[2pt]\n");
    s.push_str(
        "{\\large\\textit{\\textcolor{gris}{(formato estudiante)}}}\\\\[4pt]\n",
    );
    s.push_str("\\end{center}\n\n");
    // info table
    s.push_str("\\begin{center}\n");
    s.push_str("\\begin{tabular}{|l|p{12cm}|}\n\\hline\n");
    s.push_str(
        "\\rowcolor{granate}\\textcolor{white}{\\textbf{INFORMACIÓN BÁSICA}} & \\\\\\hline\n",
    );
    s.push_str(&format!(
        "ASIGNATURA: & {} \\\\\\hline\n",
        latex_escape(&r.meta.curso)
    ));
    s.push_str(&format!(
        "TÍTULO DE LA PRÁCTICA: & {} \\\\\\hline\n",
        latex_escape(&r.meta.titulo)
    ));
    s.push_str(&format!(
        "NÚMERO DE PRÁCTICA: & {} \\\\\\hline\n",
        latex_escape(&r.meta.lab_numero)
    ));
    s.push_str(&format!(
        "AÑO LECTIVO: & {} \\\\\\hline\n",
        latex_escape(&r.meta.periodo)
    ));
    s.push_str(&format!(
        "NRO. SEMESTRE: & {} \\\\\\hline\n",
        latex_escape(&r.meta.ciclo)
    ));
    s.push_str(&format!(
        "FECHA DE PRESENTACIÓN: & {} \\\\\\hline\n",
        latex_escape(&r.meta.fecha)
    ));
    s.push_str(&format!("HORA DE PRESENTACIÓN: & {} \\\\hline\n", latex_escape(&r.meta.hora_entrega)));
    s.push_str(&format!(
        "INTEGRANTE (s): & {} \\\\hline\n",
        latex_escape(&r.portada.integrantes.join(", "))
    ));
    s.push_str(&format!(
        "DOCENTE(s): & {} \\\\\\hline\n",
        latex_escape(&r.portada.docente)
    ));
    s.push_str("\\end{tabular}\n\\end{center}\n\n");
    s.push_str("\\section*{SOLUCIÓN Y RESULTADOS}\n");
    // sections
    for sec in &r.secciones {
        s.push_str(&format!("\\subsection{{{}}}\n", latex_escape(&sec.titulo)));
        for b in &sec.bloques {
            match b {
                sislabforge_core::Bloque::Texto { contenido } => {
                    s.push_str(&format!(
                        "{}\\par\\vspace{{4pt}}\n",
                        latex_report_text(contenido)
                    ));
                }
                sislabforge_core::Bloque::Rich { partes, .. } => {
                    for (text, fmt) in partes {
                        if fmt.bold {
                            s.push_str(&format!("\\textbf{{{}}} ", latex_escape(text)));
                        } else {
                            s.push_str(&format!("{} ", latex_escape(text)));
                        }
                    }
                    s.push_str("\\par\\vspace{4pt}\n");
                }
                sislabforge_core::Bloque::Bullet { texto } => {
                    s.push_str(&format!(
                        "\\begin{{itemize}}\\item {}\\end{{itemize}}\n",
                        latex_escape(texto)
                    ));
                }
                sislabforge_core::Bloque::Heading { texto, nivel } => {
                    if *nivel <= 1 {
                        s.push_str(&format!("\\subsection{{{}}}\n", latex_escape(texto)));
                    } else {
                        s.push_str(&format!("\\subsubsection{{{}}}\n", latex_escape(texto)));
                    }
                }
                sislabforge_core::Bloque::Comandos { path, inline, titulo } => {
                    let source = if let Some(p) = path { std::fs::read_to_string(p).unwrap_or_default() } else { inline.clone().unwrap_or_default() };
                    s.push_str(&format!("\\textbf{{{}}}\n\\begin{{verbatim}}\n{}\n\\end{{verbatim}}\n", latex_escape(titulo), source));
                }
                sislabforge_core::Bloque::Codigo {
                    path,
                    inline,
                    titulo,
                    as_image,
                    ..
                } => {
                    s.push_str(&format!(
                        "\\textit{{\\textcolor{{gris}}{{Listado. {}}}}}\\par\\vspace{{2pt}}\n",
                        latex_escape(titulo)
                    ));
                    let src = if let Some(p) = path {
                        std::fs::read_to_string(p).unwrap_or_default()
                    } else {
                        inline.clone().unwrap_or_default()
                    };
                    s.push_str("\\begin{lstlisting}\n");
                    s.push_str(&src);
                    s.push_str("\n\\end{lstlisting}\n\\vspace{4pt}\n");
                }
                sislabforge_core::Bloque::Figura { path, caption, .. } => {
                    s.push_str("\\begin{center}\n");
                    s.push_str(&format!(
                        "\\includegraphics[width=0.85\\textwidth]{{{}}}\n",
                        latex_escape(path)
                    ));
                    s.push_str(&format!(
                        "\\textit{{\\textcolor{{gris}}{{Figura. {}}}}}\n",
                        latex_escape(caption)
                    ));
                    s.push_str("\\end{center}\n\\vspace{4pt}\n");
                }
                sislabforge_core::Bloque::Tabla {
                    headers,
                    rows,
                    caption,
                    font_size,
                    ..
                } => {
                    if let Some(c) = caption {
                        s.push_str(&format!(
                            "\\textit{{\\textcolor{{gris}}{{Tabla. {}}}}}\\par\\vspace{{2pt}}\n",
                            latex_escape(c)
                        ));
                    }
                    let ncols = headers.len();
                    s.push_str(&format!(
                        "\\begin{{tabular}}{{|{}|}}\n\\hline\n",
                        "l|".repeat(ncols).trim_end_matches('|')
                    ));
                    // header row with color
                    s.push_str("\\rowcolor{granate}");
                    for h in headers {
                        s.push_str(&format!(
                            "\\textcolor{{white}}{{\\textbf{{{}}}}} & ",
                            latex_escape(h)
                        ));
                    }
                    s.push_str("\\\\\n\\hline\n");
                    for (ri, row) in rows.iter().enumerate() {
                        if ri % 2 == 1 {
                            s.push_str("\\rowcolor{alternas}");
                        }
                        for v in row {
                            s.push_str(&format!("{} & ", latex_escape(v)));
                        }
                        s.push_str("\\\\\n\\hline\n");
                    }
                    s.push_str("\\end{tabular}\n\\vspace{4pt}\n");
                }
                sislabforge_core::Bloque::Heading { texto, nivel } => {
                    if *nivel <= 1 {
                        s.push_str(&format!("\\subsection{{{}}}\n", latex_escape(texto)));
                    } else {
                        s.push_str(&format!("\\subsubsection{{{}}}\n", latex_escape(texto)));
                    }
                }
                sislabforge_core::Bloque::Ecuacion { latex, caption } => {
                    s.push_str("\\begin{center}\n");
                    s.push_str(&format!("${}$\n", latex));
                    if let Some(c) = caption {
                        s.push_str(&format!(
                            "\\textit{{\\textcolor{{gris}}{{{}}}}}\n",
                            latex_escape(c)
                        ));
                    }
                    s.push_str("\\end{center}\n\\vspace{4pt}\n");
                }
                sislabforge_core::Bloque::Diagrama { mermaid, caption } => {
                    s.push_str(
                        "\\textit{\\textcolor{gris}{(diagrama mermaid)}}\\par\\vspace{4pt}\n",
                    );
                    if let Some(c) = caption {
                        s.push_str(&format!(
                            "\\textit{{\\textcolor{{gris}}{{{}}}}}\\par\\vspace{{4pt}}\n",
                            latex_escape(c)
                        ));
                    }
                }
                sislabforge_core::Bloque::SaltoPagina => {
                    s.push_str("\\newpage\n");
                }
                _ => {}
            }
        }
    }
    // respuestas
    if !r.respuestas.is_empty() {
        s.push_str("\\newpage\n\\section{Respuestas del cuestionario}\n");
        for (i, ans) in r.respuestas.iter().enumerate() {
            if !ans.trim().is_empty() {
                s.push_str(&format!(
                    "\\textbf{{R{}.}} {}\\par\\vspace{{4pt}}\n",
                    i + 1,
                    latex_escape(ans)
                ));
            }
        }
    }
    // referencias
    s.push_str("\\section{RETROALIMENTACIÓN GENERAL}\n\\vspace{1em}\n\\section{REFERENCIAS Y BIBLIOGRAFÍA}\n");
    for (i, ref_) in r.referencias.iter().enumerate() {
        s.push_str(&format!(
            "[{}] {}\\par\\vspace{{2pt}}\n",
            i + 1,
            latex_escape(ref_)
        ));
    }
    // anexo
    if let Some(anexo) = &r.anexo {
        s.push_str("\\newpage\n\\section{Anexo}\n");
        s.push_str(&format!(
            "\\textbf{{{}}}\\par\\vspace{{4pt}}\n",
            latex_escape(&anexo.titulo)
        ));
        if !anexo.estructura.is_empty() {
            s.push_str("\\begin{tabular}{|l|p{10cm}|}\\hline\n");
            s.push_str("\\rowcolor{granate}\\textcolor{white}{\\textbf{Ruta}} & \\textcolor{white}{\\textbf{Contenido}} \\\\\\hline\n");
            for (p, c) in &anexo.estructura {
                s.push_str(&format!(
                    "{} & {} \\\\\\hline\n",
                    latex_escape(p),
                    latex_escape(c)
                ));
            }
            s.push_str("\\end{tabular}\n\\vspace{4pt}\n");
        }
        if !anexo.comandos.is_empty() {
            s.push_str("\\textbf{Compilación y ejecución:}\\par\\vspace{2pt}\n");
            s.push_str("\\begin{lstlisting}\n");
            s.push_str(&anexo.comandos);
            s.push_str("\n\\end{lstlisting}\n");
        }
    }
    s.push_str("\\end{document}\n");
    s
}

fn latex_escape(s: &str) -> String {
    s.replace('\\', "\\textbackslash{}")
        .replace('&', "\\&")
        .replace('%', "\\%")
        .replace('$', "\\$")
        .replace('#', "\\#")
        .replace('_', "\\_")
        .replace('{', "\\{")
        .replace('}', "\\}")
        .replace('~', "\\textasciitilde{}")
        .replace('^', "\\textasciicircum{}")
}

pub fn generate_typst(r: &LabReport) -> String {
    // reuse pdf source
    crate::pdf_gen::generate_typst_source(r)
}

pub fn generate_html(r: &LabReport) -> String {
    let mut s = String::new();
    s.push_str("<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>");
    s.push_str(&html_escape(&r.meta.titulo));
    s.push_str("</title><style>");
    s.push_str(include_str!("../../../assets/templates/estudiante.css"));
    s.push_str("</style></head><body>");
    s.push_str("<header class=\"brand\">SisLabForge</header>");
    s.push_str("<h1>INFORME DE LABORATORIO</h1><p class=\"subtitle\">(formato estudiante)</p><table class=\"cover\"><tbody>");
    let student_names = r.portada.integrantes.join(", ");
    let fields = [
        ("ASIGNATURA:", r.meta.curso.as_str()),
        ("TÍTULO DE LA PRÁCTICA:", r.meta.titulo.as_str()),
        ("NÚMERO DE PRÁCTICA:", r.meta.lab_numero.as_str()),
        ("AÑO LECTIVO:", r.meta.periodo.as_str()),
        ("NRO. SEMESTRE:", r.meta.ciclo.as_str()),
        ("FECHA DE PRESENTACIÓN:", r.meta.fecha.as_str()),
        ("HORA DE PRESENTACIÓN:", r.meta.hora_entrega.as_str()),
        ("INTEGRANTE (s):", student_names.as_str()),
        ("DOCENTE(s):", r.portada.docente.as_str()),
    ];
    for (label, value) in fields {
        s.push_str(&format!("<tr><td>{}</td><td>{}</td></tr>", label, html_escape(value)));
    }
    s.push_str("</tbody></table><h2>SOLUCIÓN Y RESULTADOS</h2>");
    for sec in &r.secciones {
        if sec.page_break { s.push_str("<div class=\"page-break\"></div>"); }
        s.push_str(&format!("<h3>{}</h3>", html_escape(&sec.titulo)));
        for b in &sec.bloques {
            match b {
                sislabforge_core::Bloque::Texto { contenido } => s.push_str(&format!("<p>{}</p>", html_report_text(contenido))),
                sislabforge_core::Bloque::Rich { partes, .. } => {
                    s.push_str("<p>");
                    for (text, fmt) in partes {
                        let value = html_escape(text);
                        if fmt.bold { s.push_str(&format!("<strong>{}</strong>", value)); }
                        else if fmt.italic { s.push_str(&format!("<em>{}</em>", value)); }
                        else { s.push_str(&value); }
                    }
                    s.push_str("</p>");
                }
                sislabforge_core::Bloque::Bullet { texto } => s.push_str(&format!("<ul><li>{}</li></ul>", html_escape(texto))),
                sislabforge_core::Bloque::Lista { items } => {
                    s.push_str("<ul>"); for item in items { s.push_str(&format!("<li>{}</li>", html_escape(item))); } s.push_str("</ul>");
                }
                sislabforge_core::Bloque::Codigo { path, inline, titulo, .. }
                | sislabforge_core::Bloque::Comandos { path, inline, titulo } => {
                    let src = if let Some(p) = path { std::fs::read_to_string(p).unwrap_or_default() } else { inline.clone().unwrap_or_default() };
                    s.push_str(&format!("<p><em>{}</em></p><pre><code>{}</code></pre>", html_escape(titulo), html_escape(&src)));
                }
                sislabforge_core::Bloque::Figura { path, caption, .. } => s.push_str(&format!("<figure><img src=\"{}\" alt=\"{}\"><figcaption>{}</figcaption></figure>", html_escape(path), html_escape(caption), html_escape(caption))),
                sislabforge_core::Bloque::Tabla { headers, rows, caption, .. } => {
                    if let Some(c) = caption { s.push_str(&format!("<p><em>{}</em></p>", html_escape(c))); }
                    s.push_str("<table class=\"data\"><thead><tr>");
                    for h in headers { s.push_str(&format!("<th>{}</th>", html_escape(h))); }
                    s.push_str("</tr></thead><tbody>");
                    for row in rows { s.push_str("<tr>"); for v in row { s.push_str(&format!("<td>{}</td>", html_escape(v))); } s.push_str("</tr>"); }
                    s.push_str("</tbody></table>");
                }
                sislabforge_core::Bloque::Heading { texto, .. } => s.push_str(&format!("<h3>{}</h3>", html_escape(texto))),
                sislabforge_core::Bloque::Ecuacion { latex, caption } => {
                    s.push_str(&format!("<p class=\"equation\">{}</p>", html_escape(latex)));
                    if let Some(c) = caption { s.push_str(&format!("<p><em>{}</em></p>", html_escape(c))); }
                }
                sislabforge_core::Bloque::Diagrama { mermaid, caption } => {
                    s.push_str(&format!("<pre>{}</pre>", html_escape(mermaid)));
                    if let Some(c) = caption { s.push_str(&format!("<p><em>{}</em></p>", html_escape(c))); }
                }
                sislabforge_core::Bloque::SaltoPagina => s.push_str("<div class=\"page-break\"></div>"),
            }
        }
    }
    s.push_str("<h2>RETROALIMENTACIÓN GENERAL</h2><div class=\"feedback\"></div><h2>REFERENCIAS Y BIBLIOGRAFÍA</h2><ol>");
    for reference in &r.referencias { s.push_str(&format!("<li>{}</li>", html_escape(reference))); }
    s.push_str("</ol>");
    if let Some(a) = &r.anexo {
        s.push_str(&format!("<h2>{}</h2>", html_escape(&a.titulo)));
        for (label, value) in &a.estructura { s.push_str(&format!("<p><strong>{}</strong> {}</p>", html_escape(label), html_escape(value))); }
        if !a.comandos.is_empty() { s.push_str(&format!("<pre>{}</pre>", html_escape(&a.comandos))); }
    }
    s.push_str("<footer>\u{00a0}</footer></body></html>");
    s
}

fn markdown_report_text(value: &str) -> String {
    if ["Ejercicio ", "Enunciado", "Pregunta "].iter().any(|p| value.trim_start().starts_with(p)) {
        return format!("**{}**", value);
    }
    value.replace("Explicación.", "**Explicación.**").replace("Resultado.", "**Resultado.**")
}

fn latex_report_text(value: &str) -> String {
    if ["Ejercicio ", "Enunciado", "Pregunta "].iter().any(|p| value.trim_start().starts_with(p)) {
        return format!("\\textbf{{{}}}", latex_escape(value));
    }
    latex_escape(value).replace("Explicación.", "\\textbf{Explicación.}").replace("Resultado.", "\\textbf{Resultado.}")
}

fn html_report_text(value: &str) -> String {
    let escaped = html_escape(value);
    if ["Ejercicio ", "Enunciado", "Pregunta "].iter().any(|p| value.trim_start().starts_with(p)) {
        return format!("<strong>{}</strong>", escaped);
    }
    escaped.replace("Explicación.", "<strong>Explicación.</strong>").replace("Resultado.", "<strong>Resultado.</strong>")
}

fn html_escape(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
}
