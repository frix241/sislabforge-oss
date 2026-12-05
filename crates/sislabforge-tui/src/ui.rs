use crate::app::{App, View, COMMANDS};
use ratatui::{
    layout::{Constraint, Direction, Layout, Rect},
    style::{Color, Modifier, Style},
    text::{Line, Span},
    widgets::{Block, BorderType, Borders, Clear, List, ListItem, ListState, Paragraph, Wrap},
    Frame,
};
use sislabforge_core::Bloque;

const BG: Color = Color::Rgb(18, 19, 26);
const PANEL: Color = Color::Rgb(25, 27, 37);
const LINE: Color = Color::Rgb(48, 51, 67);
const TEXT: Color = Color::Rgb(222, 224, 238);
const MUTED: Color = Color::Rgb(158, 150, 166);
const ACCENT: Color = Color::Rgb(242, 190, 114);
const MINT: Color = Color::Rgb(143, 218, 194);
const ORANGE: Color = Color::Rgb(244, 139, 98);
const RED: Color = Color::Rgb(244, 139, 158);
fn style(color: Color) -> Style {
    Style::default().fg(color)
}
fn panel(title: &str) -> Block<'_> {
    Block::default()
        .title(format!(" {title} "))
        .borders(Borders::ALL)
        .border_type(BorderType::Rounded)
        .border_style(style(LINE))
        .style(Style::default().bg(BG).fg(TEXT))
}
fn line<'a>(text: impl Into<String>, color: Color) -> Line<'a> {
    Line::from(Span::styled(text.into(), style(color)))
}
fn paragraph(f: &mut Frame, area: Rect, lines: Vec<Line>, scroll: u16) {
    f.render_widget(
        Paragraph::new(lines)
            .wrap(Wrap { trim: false })
            .scroll((scroll, 0)),
        area,
    );
}
fn list(f: &mut Frame, area: Rect, items: Vec<ListItem>, selected: usize, title: &str) {
    let widget = List::new(items)
        .block(panel(title))
        .highlight_style(
            Style::default()
                .bg(Color::Rgb(44, 40, 62))
                .fg(ACCENT)
                .add_modifier(Modifier::BOLD),
        )
        .highlight_symbol(" ▌ ");
    let mut state = ListState::default().with_selected(Some(selected));
    f.render_stateful_widget(widget, area, &mut state);
}

pub fn draw(f: &mut Frame, app: &App) {
    let area = f.area();
    f.render_widget(
        Block::default().style(Style::default().bg(BG).fg(TEXT)),
        area,
    );
    if area.width < 44 || area.height < 16 {
        paragraph(
            f,
            area,
            vec![
                line(" SisLabForge", ACCENT),
                line(" Amplía la terminal a 44 × 16 o más.", MUTED),
            ],
            0,
        );
        return;
    }
    let rows = Layout::default()
        .direction(Direction::Vertical)
        .constraints([
            Constraint::Length(3),
            Constraint::Min(4),
            Constraint::Length(4),
            Constraint::Length(1),
        ])
        .split(area);
    let header = Layout::default()
        .direction(Direction::Horizontal)
        .constraints([Constraint::Min(18), Constraint::Length(27)])
        .split(rows[0]);
    let mut title = vec![
        Span::styled("  ◈ ", style(ACCENT)),
        Span::styled("SisLabForge", style(TEXT).add_modifier(Modifier::BOLD)),
        Span::styled("  /  ", style(LINE)),
        Span::styled(app.view.title(), style(MUTED)),
    ];
    if app.dirty {
        title.push(Span::styled("  ● sin guardar", style(ORANGE)));
    }
    f.render_widget(
        Paragraph::new(Line::from(title)).block(
            Block::default()
                .borders(Borders::BOTTOM)
                .border_style(style(LINE)),
        ),
        header[0],
    );
    f.render_widget(
        Paragraph::new(Line::from(vec![
            Span::styled("● ", style(MINT)),
            Span::styled("Alacritty", style(TEXT)),
            Span::styled(" / ", style(MUTED)),
            Span::styled("fish  ", style(ACCENT)),
        ]))
        .block(
            Block::default()
                .borders(Borders::BOTTOM)
                .border_style(style(LINE)),
        ),
        header[1],
    );
    let body = if app.sidebar && area.width >= 110 {
        let cols = Layout::default()
            .direction(Direction::Horizontal)
            .constraints([Constraint::Min(50), Constraint::Length(29)])
            .split(rows[1]);
        sidebar(f, cols[1], app);
        cols[0]
    } else {
        rows[1]
    };
    let has_logs = !app.logs.is_empty() || app.busy().is_some();
    let main = if has_logs {
        let chunks = Layout::default()
            .direction(Direction::Vertical)
            .constraints([
                Constraint::Min(8),
                Constraint::Length((body.height / 3).clamp(4, 10)),
            ])
            .split(body);
        let block = panel("Registro de ejecución");
        let inner = block.inner(chunks[1]);
        f.render_widget(block, chunks[1]);
        let take = inner.height as usize;
        paragraph(
            f,
            inner,
            app.logs
                .iter()
                .skip(app.logs.len().saturating_sub(take))
                .map(|s| line(format!(" {s}"), MUTED))
                .collect(),
            0,
        );
        chunks[0]
    } else {
        body
    };
    match app.view {
        View::Overview => overview(f, main, app),
        View::Sections => sections(f, main, app),
        View::Tasks => tasks(f, main, app),
        View::Evidence => evidence(f, main, app),
        View::Guide => {
            let block = panel("Guía de la práctica · PgUp / PgDn");
            let inner = block.inner(main);
            f.render_widget(block, main);
            let content = if app.guide.is_empty() {
                "Importa la guía con /guide ruta/al/documento.pdf"
            } else {
                &app.guide
            };
            paragraph(
                f,
                inner,
                content.lines().map(|s| line(s, TEXT)).collect(),
                app.scroll,
            );
        }
        View::Help => help(f, main, app.scroll),
    }
    let command = Block::default()
        .borders(Borders::ALL)
        .border_type(BorderType::Rounded)
        .border_style(style(if app.busy().is_some() { ORANGE } else { ACCENT }))
        .title(" Comando ")
        .title_bottom(" Ctrl+P acciones · Tab cambiar vista ");
    let inner = command.inner(rows[2]);
    f.render_widget(command, rows[2]);
    let available = inner.width.saturating_sub(5) as usize;
    let input: String = app
        .input
        .chars()
        .rev()
        .take(available)
        .collect::<Vec<_>>()
        .into_iter()
        .rev()
        .collect();
    f.render_widget(
        Paragraph::new(Line::from(vec![
            Span::styled(" ❯ ", style(ACCENT)),
            Span::styled(
                if app.input.is_empty() {
                    "Escribe / para empezar…".into()
                } else {
                    input.clone()
                },
                style(if app.input.is_empty() { MUTED } else { TEXT }),
            ),
        ])),
        inner,
    );
    if !app.palette {
        f.set_cursor_position((
            inner.x + 3 + input.chars().count().min(available) as u16,
            inner.y,
        ));
    }
    let (status, color) = if let Some(busy) = app.busy() {
        (format!("  ◌ {busy}"), ACCENT)
    } else if let Some(entry) = app.entries.last() {
        (
            format!("  {} · {}", entry.label, entry.message),
            if entry.error { ORANGE } else { MUTED },
        )
    } else {
        let context = if app.path.is_some() {
            "workspace listo"
        } else {
            "elige o crea un laboratorio"
        };
        (
            format!("  {context}  ·  Ctrl+1…5 vistas  ·  Ctrl+S guardar  ·  Ctrl+C salir"),
            MUTED,
        )
    };
    f.render_widget(Paragraph::new(status).style(style(color)), rows[3]);
    if app.palette {
        palette(f, app);
    }
}

fn sidebar(f: &mut Frame, area: Rect, app: &App) {
    let block = Block::default()
        .borders(Borders::LEFT)
        .border_style(style(LINE))
        .style(Style::default().bg(PANEL));
    let inner = block.inner(area);
    f.render_widget(block, area);
    let name = app
        .path
        .as_ref()
        .and_then(|p| p.parent())
        .and_then(|p| p.file_name())
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_else(|| "Sin laboratorio".into());
    let done = app
        .report
        .workflow
        .coverage
        .iter()
        .filter(|i| i.status == "done")
        .count();
    let mut lines = vec![
        line("", TEXT),
        line("  WORKSPACE", MUTED),
        line(format!("  {name}"), ACCENT),
        line("", TEXT),
    ];
    for (i, view) in [
        View::Overview,
        View::Sections,
        View::Tasks,
        View::Evidence,
        View::Guide,
    ]
    .iter()
    .enumerate()
    {
        lines.push(line(
            format!(
                "  {} {}  {}",
                if *view == app.view { "▸" } else { " " },
                i + 1,
                view.title()
            ),
            if *view == app.view { ACCENT } else { MUTED },
        ));
    }
    lines.extend([
        line("", TEXT),
        line("  PROGRESO", MUTED),
        line(format!("  {} secciones", app.report.secciones.len()), TEXT),
        line(
            format!("  {} actividades", app.report.workflow.tasks.len()),
            TEXT,
        ),
        line(
            format!("  {} registros de evidencia", app.evidence.len()),
            TEXT,
        ),
        line(
            format!(
                "  {done}/{} requisitos cubiertos",
                app.report.workflow.coverage.len()
            ),
            MINT,
        ),
        line("", TEXT),
        line("  ENTORNO", MUTED),
        line(
            format!(
                "  {}",
                if app.report.workflow.language.is_empty() {
                    "Lenguaje por definir"
                } else {
                    &app.report.workflow.language
                }
            ),
            TEXT,
        ),
        line("  SisLabForge · Informes", MUTED),
        line("  Salida DOCX + PDF", MUTED),
        line("", TEXT),
        line("  Ctrl+B ocultar panel", MUTED),
    ]);
    paragraph(f, inner, lines, 0);
}
fn overview(f: &mut Frame, area: Rect, app: &App) {
    if app.path.is_none() {
        let rows = Layout::default()
            .direction(Direction::Vertical)
            .constraints([
                Constraint::Length(if area.height > 23 { 13 } else { 8 }),
                Constraint::Min(3),
            ])
            .split(area);
        let mut lines = vec![
            line("", TEXT),
            line("         ◈  S I S L A B F O R G E", ACCENT),
            line("", TEXT),
            line(
                "         De la guía a un informe que da gusto entregar.",
                TEXT,
            ),
            line(
                "         Código, evidencias reales y formato estudiante.",
                MUTED,
            ),
            line("", TEXT),
            line(
                "         /new mi-laboratorio     Ctrl+P explorar acciones",
                MINT,
            ),
        ];
        if rows[0].height > 10 {
            lines.extend([
                line("", TEXT),
                line("         01  Lee la guía    02  Resuelve y ejecuta", MUTED),
                line("         03  Revisa        04  Genera DOCX + PDF", MUTED),
            ]);
        }
        paragraph(f, rows[0], lines, 0);
        let items = if app.labs.is_empty() {
            vec![ListItem::new(line(
                "    Aún no hay laboratorios. Crea el primero con /new ruta",
                MUTED,
            ))]
        } else {
            app.labs
                .iter()
                .map(|p| {
                    ListItem::new(vec![
                        line(
                            format!(
                                " {}",
                                if p.file_stem().and_then(|s| s.to_str()) == Some("lab") {
                                    p.parent()
                                        .and_then(|p| p.file_name())
                                        .unwrap_or_default()
                                        .to_string_lossy()
                                } else {
                                    p.file_stem().unwrap_or_default().to_string_lossy()
                                }
                            ),
                            TEXT,
                        ),
                        line(format!(" {}", p.display()), MUTED),
                        line("", TEXT),
                    ])
                })
                .collect()
        };
        list(
            f,
            rows[1],
            items,
            app.selected,
            "Laboratorios · ↑ ↓ Enter abrir",
        );
    } else {
        let block = panel("Sesión de trabajo");
        let inner = block.inner(area);
        f.render_widget(block, area);
        let mut lines = vec![
            line("", TEXT),
            line(format!("  {}", app.report.meta.titulo), ACCENT),
            line(
                format!(
                    "  {} · Práctica {}",
                    app.report.meta.curso, app.report.meta.lab_numero
                ),
                MUTED,
            ),
            line("", TEXT),
        ];
        if app.entries.is_empty() {
            lines.push(line(
                "  Revisa la guía y completa los datos con /set.",
                TEXT,
            ));
        }
        for entry in app
            .entries
            .iter()
            .rev()
            .take(6)
            .collect::<Vec<_>>()
            .into_iter()
            .rev()
        {
            lines.push(line(
                format!("  {} {}", if entry.error { "!" } else { "◆" }, entry.label),
                if entry.error { RED } else { MINT },
            ));
            lines.push(line(format!("    {}", entry.message), TEXT));
            lines.push(line("", TEXT));
        }
        lines.push(line(
            "  /guide importar · /task añadir · /edit contenido · /export generar",
            MUTED,
        ));
        paragraph(f, inner, lines, app.scroll);
    }
}
fn split_content(area: Rect) -> (Rect, Option<Rect>) {
    if area.width >= 78 {
        let c = Layout::default()
            .direction(Direction::Horizontal)
            .constraints([Constraint::Percentage(36), Constraint::Percentage(64)])
            .split(area);
        (c[0], Some(c[1]))
    } else {
        let c = Layout::default()
            .direction(Direction::Vertical)
            .constraints([
                Constraint::Length((area.height / 3).clamp(3, 8)),
                Constraint::Min(3),
            ])
            .split(area);
        (c[0], Some(c[1]))
    }
}

fn block_lines(block: &Bloque) -> Vec<Line<'static>> {
    match block {
        Bloque::Texto { contenido } => vec![line(contenido, TEXT), line("", TEXT)],
        Bloque::Heading { texto, .. } => vec![line(texto, ACCENT)],
        Bloque::Comandos {path, inline, titulo} => vec![
            line(format!("Comandos · {titulo}"), MINT),
            line(path.clone().or(inline.clone()).unwrap_or_default(), MUTED),
        ],
        Bloque::Codigo {
            path,
            inline,
            titulo,
            ..
        } => vec![
            line(format!("Listado · {titulo}"), MINT),
            line(path.clone().or(inline.clone()).unwrap_or_default(), MUTED),
        ],
        Bloque::Figura { path, caption, .. } => {
            vec![line(format!("Figura · {caption}"), MINT), line(path, MUTED)]
        }
        Bloque::Bullet { texto } => vec![line(format!("• {texto}"), TEXT)],
        Bloque::Tabla { headers, rows, .. } => vec![
            line(headers.join(" │ "), MINT),
            line(format!("{} filas", rows.len()), MUTED),
        ],
        Bloque::Ecuacion { latex, .. } => vec![line(latex, ORANGE)],
        Bloque::Lista { items } => items.iter().map(|s| line(format!("• {s}"), TEXT)).collect(),
        Bloque::Rich { partes, .. } => vec![line(
            partes.iter().map(|p| p.0.as_str()).collect::<String>(),
            TEXT,
        )],
        _ => vec![line("Diagrama / salto de página", MUTED)],
    }
}
fn sections(f: &mut Frame, area: Rect, app: &App) {
    let (left, right) = split_content(area);
    list(
        f,
        left,
        app.report
            .secciones
            .iter()
            .map(|s| {
                ListItem::new(vec![
                    line(format!(" {}", s.titulo), TEXT),
                    line(format!(" {} bloques · {}", s.bloques.len(), s.id), MUTED),
                    line("", TEXT),
                ])
            })
            .collect(),
        app.selected,
        "Secciones",
    );
    if let Some(right) = right {
        let block = panel("Contenido · /edit editar · PgDn desplazar");
        let inner = block.inner(right);
        f.render_widget(block, right);
        let lines = app
            .report
            .secciones
            .get(app.selected)
            .map(|s| s.bloques.iter().flat_map(block_lines).collect())
            .unwrap_or_else(|| vec![line("El contenido se prepara con la skill o /edit.", MUTED)]);
        paragraph(f, inner, lines, app.scroll);
    }
}
fn tasks(f: &mut Frame, area: Rect, app: &App) {
    let (left, right) = split_content(area);
    let items = app
        .report
        .workflow
        .tasks
        .iter()
        .map(|t| {
            ListItem::new(vec![
                line(format!(" {}", t.id), MINT),
                line(format!(" {}", t.command), MUTED),
                line("", TEXT),
            ])
        })
        .collect();
    list(f, left, items, app.selected, "Actividades · /run ejecutar");
    if let Some(right) = right {
        let block = panel("Ejecución reproducible");
        let inner = block.inner(right);
        f.render_widget(block, right);
        let lines = if let Some(t) = app.report.workflow.tasks.get(app.selected) {
            vec![
                line(format!("Actividad {}", t.id), ACCENT),
                line("", TEXT),
                line(&t.command, TEXT),
                line("", TEXT),
                line(format!("Directorio: {}", t.cwd), MUTED),
                line(format!("Límite: {}s", t.timeout), MUTED),
                line(
                    format!(
                        "Captura real: {}",
                        if t.capture {
                            "Alacritty + fish"
                        } else {
                            "solo log"
                        }
                    ),
                    MINT,
                ),
                line("", TEXT),
                line("/run ejecuta la actividad seleccionada.", TEXT),
                line(
                    "Los registros guardan el comando y las huellas de sus archivos.",
                    MUTED,
                ),
            ]
        } else {
            vec![
                line("Añade una actividad:", TEXT),
                line("/task ejercicio-1 python src/ejercicio.py", MINT),
                line("", TEXT),
                line(
                    "Usa /edit para declarar fuentes y archivos esperados.",
                    MUTED,
                ),
            ]
        };
        paragraph(f, inner, lines, app.scroll);
    }
}
fn evidence(f: &mut Frame, area: Rect, app: &App) {
    let (left, right) = split_content(area);
    list(
        f,
        left,
        app.evidence
            .iter()
            .map(|p| {
                ListItem::new(line(
                    format!(" {}", p.file_stem().unwrap_or_default().to_string_lossy()),
                    MINT,
                ))
            })
            .collect(),
        app.selected,
        "Registros de evidencia",
    );
    if let Some(right) = right {
        let block = panel("Comando · resultado · archivos");
        let inner = block.inner(right);
        f.render_widget(block, right);
        let content = app
            .evidence
            .get(app.selected)
            .and_then(|p| std::fs::read_to_string(p).ok())
            .unwrap_or_else(|| "Ejecuta una actividad para registrar evidencias reales.".into());
        paragraph(
            f,
            inner,
            content.lines().map(|s| line(s, TEXT)).collect(),
            app.scroll,
        );
    }
}
fn help(f: &mut Frame, area: Rect, scroll: u16) {
    let block = panel("Guía rápida · PgUp / PgDn");
    let inner = block.inner(area);
    f.render_widget(block, area);
    let mut lines=vec![line("UN FLUJO, CUALQUIER LENGUAJE",ACCENT),line("",TEXT),line("/new laboratorios/practica-01",MINT),line("/guide /ruta/guia.pdf",MINT),line("/set curso Sistemas Operativos",MINT),line("/set integrantes Apellidos, Nombres",MINT),line("/task ejercicio-1 python src/ejercicio.py",MINT),line("/run ejercicio-1",MINT),line("/text conclusiones La ejecución mostró…",MINT),line("/validate",MINT),line("/draft   o   /export",MINT),line("",TEXT),line("CONTENIDO DEL INFORME",ACCENT),line("La skill skills/informes-laboratorio-generico/SKILL.md guía al agente para resolver la práctica y preparar lab.json5. La TUI administra documentos, actividades, evidencias y exportación; no tiene un modelo de IA conectado.",TEXT),line("",TEXT),line("ATAJOS",ACCENT),line("Ctrl+P acciones · Ctrl+S guardar · Ctrl+B panel lateral",MUTED),line("Tab vistas · ↑ ↓ seleccionar · PgUp/PgDn desplazar",MUTED),line("Esc inicio · Ctrl+U limpiar comando · Ctrl+C salir",MUTED),line("",TEXT),line("/edit abre lab.json5 con $EDITOR (ejecutable; predeterminado nano).",TEXT),line("Los comandos de actividad usan sintaxis fish. Las rutas de /open, /new y /guide pueden contener espacios sin comillas adicionales.",TEXT),line("",TEXT)];
    for (cmd, desc) in COMMANDS {
        lines.push(line(format!("{cmd}  {desc}"), MUTED));
    }
    paragraph(f, inner, lines, scroll);
}
fn palette(f: &mut Frame, app: &App) {
    let outer = f.area();
    let width = outer.width.saturating_sub(6).min(76);
    let height = outer.height.saturating_sub(4).min(20);
    let area = Rect::new(
        (outer.width - width) / 2,
        (outer.height - height) / 2,
        width,
        height,
    );
    f.render_widget(Clear, area);
    let block = panel("Acciones · Esc cerrar");
    let inner = block.inner(area);
    f.render_widget(block, area);
    let rows = Layout::default()
        .direction(Direction::Vertical)
        .constraints([Constraint::Length(2), Constraint::Min(1)])
        .split(inner);
    f.render_widget(
        Paragraph::new(format!(" ❯ {}", app.palette_query)).style(style(ACCENT)),
        rows[0],
    );
    let items = app
        .filtered_commands()
        .iter()
        .map(|i| {
            ListItem::new(Line::from(vec![
                Span::styled(format!(" {:12}", COMMANDS[*i].0), style(MINT)),
                Span::styled(COMMANDS[*i].1, style(TEXT)),
            ]))
        })
        .collect::<Vec<_>>();
    let mut state = ListState::default().with_selected(Some(app.palette_selected));
    f.render_stateful_widget(
        List::new(items)
            .highlight_style(Style::default().bg(Color::Rgb(44, 40, 62)))
            .highlight_symbol("▸ "),
        rows[1],
        &mut state,
    );
    f.set_cursor_position((
        rows[0].x
            + 3
            + app
                .palette_query
                .chars()
                .count()
                .min(width.saturating_sub(6) as usize) as u16,
        rows[0].y,
    ));
}

#[cfg(test)]
mod tests {
    use super::*;
    use ratatui::{backend::TestBackend, Terminal};
    #[test]
    fn renders_all_views_at_supported_sizes() {
        for (width, height) in [(44, 16), (80, 24), (120, 40), (180, 50)] {
            let mut terminal = Terminal::new(TestBackend::new(width, height)).unwrap();
            let mut app = App::new();
            for view in [
                View::Overview,
                View::Sections,
                View::Tasks,
                View::Evidence,
                View::Guide,
                View::Help,
            ] {
                app.view = view;
                terminal.draw(|f| draw(f, &app)).unwrap();
                app.palette = true;
                terminal.draw(|f| draw(f, &app)).unwrap();
                app.palette = false;
            }
        }
    }
}

#[cfg(test)]
mod previews {
    use super::*;
    use ratatui::{backend::TestBackend, Terminal};
    use std::path::Path;
    fn escape(s: &str) -> String {
        s.replace('&', "&amp;")
            .replace('<', "&lt;")
            .replace('>', "&gt;")
            .replace('"', "&quot;")
    }
    fn color(c: Color, default: &str) -> String {
        match c {
            Color::Rgb(r, g, b) => format!("#{r:02x}{g:02x}{b:02x}"),
            _ => default.into(),
        }
    }
    fn export(app: &App, path: &Path) {
        let mut terminal = Terminal::new(TestBackend::new(130, 38)).unwrap();
        terminal.draw(|f| draw(f, app)).unwrap();
        let buffer = terminal.backend().buffer();
        let mut svg=String::from("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1300\" height=\"760\" viewBox=\"0 0 1300 760\"><rect width=\"1300\" height=\"760\" fill=\"#12131a\"/><g font-family=\"DejaVu Sans Mono,monospace\" font-size=\"15\">");
        for y in 0..38 {
            for x in 0..130 {
                let cell = &buffer[(x, y)];
                let bg = color(cell.bg, "#12131a");
                if bg != "#12131a" {
                    svg.push_str(&format!(
                        "<rect x=\"{}\" y=\"{}\" width=\"10\" height=\"20\" fill=\"{}\"/>",
                        x * 10,
                        y * 20,
                        bg
                    ));
                }
                if cell.symbol() != " " {
                    svg.push_str(&format!(
                        "<text x=\"{}\" y=\"{}\" fill=\"{}\">{}</text>",
                        x * 10,
                        y * 20 + 15,
                        color(cell.fg, "#dee0ee"),
                        escape(cell.symbol())
                    ));
                }
            }
        }
        svg.push_str("</g></svg>");
        std::fs::write(path, svg).unwrap();
    }
    #[test]
    fn export_design_previews_when_requested() {
        let Ok(dir) = std::env::var("SISLABFORGE_PREVIEW_DIR") else {
            return;
        };
        let dir = std::path::PathBuf::from(dir);
        std::fs::create_dir_all(&dir).unwrap();
        let mut app = App::new();
        let root = crate::workflow::root();
        app.labs = vec![
            Path::new("examples/python/lab.json5").to_path_buf(),
            Path::new("examples/octave/lab.json5").to_path_buf(),
        ];
        export(&app, &dir.join("inicio.svg"));
        app.open(root.join("examples/python/lab.json5"));
        app.view = View::Tasks;
        export(&app, &dir.join("actividades.svg"));
        app.palette = true;
        export(&app, &dir.join("acciones.svg"));
    }
}
