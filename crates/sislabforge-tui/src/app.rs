use anyhow::Result;
use crossterm::event::{self, Event, KeyCode, KeyEventKind, KeyModifiers};
use ratatui::{backend::Backend, Terminal};
use sislabforge_core::{Bloque, LabReport, Task};
use std::{
    io::{BufRead, BufReader},
    path::{Path, PathBuf},
    process::Stdio,
    sync::mpsc,
    time::{Duration, Instant},
};

pub const COMMANDS: &[(&str, &str)] = &[
    ("/new ", "Crear laboratorio · /new ruta"),
    ("/open ", "Abrir informe · /open ruta/lab.json5"),
    ("/guide ", "Importar y leer guía PDF, DOCX o texto"),
    (
        "/set ",
        "Completar metadatos · /set curso Métodos Numéricos",
    ),
    ("/task ", "Añadir actividad · /task id comando fish"),
    (
        "/run",
        "Ejecutar actividad seleccionada en Alacritty + fish",
    ),
    ("/validate", "Revisar contenido y evidencias"),
    ("/export", "Generar DOCX y PDF finales"),
    ("/draft", "Generar un borrador DOCX y PDF"),
    ("/edit", "Editar contenido con $EDITOR"),
    ("/save", "Guardar laboratorio"),
    ("/files", "Abrir carpeta del laboratorio"),
    ("/help", "Atajos y flujo de trabajo"),
    ("/doctor", "Revisar dependencias y backend gráfico"),
    ("/quit", "Salir de SisLabForge"),
];
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum View {
    Overview,
    Sections,
    Tasks,
    Evidence,
    Guide,
    Help,
}
impl View {
    pub fn title(self) -> &'static str {
        match self {
            Self::Overview => "Resumen",
            Self::Sections => "Informe",
            Self::Tasks => "Actividades",
            Self::Evidence => "Evidencias",
            Self::Guide => "Guía",
            Self::Help => "Ayuda",
        }
    }
}
pub struct Entry {
    pub label: String,
    pub message: String,
    pub error: bool,
}
enum JobEvent {
    Line(String),
    Done(bool),
}
struct Job {
    receiver: mpsc::Receiver<JobEvent>,
    started: Instant,
    label: String,
}

pub struct App {
    pub report: LabReport,
    pub path: Option<PathBuf>,
    pub labs: Vec<PathBuf>,
    pub selected: usize,
    pub view: View,
    pub input: String,
    pub palette: bool,
    pub palette_query: String,
    pub palette_selected: usize,
    pub entries: Vec<Entry>,
    pub logs: Vec<String>,
    pub scroll: u16,
    pub sidebar: bool,
    pub should_quit: bool,
    pub dirty: bool,
    pub guide: String,
    pub evidence: Vec<PathBuf>,
    pub edit_requested: bool,
    job: Option<Job>,
}
impl App {
    pub fn new() -> Self {
        let mut app = Self {
            report: LabReport::default(),
            path: None,
            labs: vec![],
            selected: 0,
            view: View::Overview,
            input: String::new(),
            palette: false,
            palette_query: String::new(),
            palette_selected: 0,
            entries: vec![],
            logs: vec![],
            scroll: 0,
            sidebar: true,
            should_quit: false,
            dirty: false,
            guide: String::new(),
            evidence: vec![],
            edit_requested: false,
            job: None,
        };
        app.scan();
        app
    }
    fn scan(&mut self) {
        fn walk(dir: &Path, depth: u8, found: &mut Vec<PathBuf>) {
            if depth == 0 {
                return;
            }
            if let Ok(entries) = std::fs::read_dir(dir) {
                for entry in entries.flatten() {
                    let path = entry.path();
                    if path.is_dir()
                        && !matches!(
                            entry.file_name().to_str(),
                            Some("target" | ".git" | "node_modules" | "archive" | "assets" | "build" | ".venv" | ".agents")
                        )
                    {
                        walk(&path, depth - 1, found);
                    } else if path.file_name().and_then(|s| s.to_str()) == Some("lab.json5") {
                        found.push(path);
                    }
                }
            }
        }
        self.labs.clear();
        walk(Path::new("."), 3, &mut self.labs);
        self.labs.sort();
        self.labs.dedup();
    }
    pub fn base(&self) -> PathBuf {
        self.path
            .as_ref()
            .and_then(|p| p.parent())
            .unwrap_or(Path::new("."))
            .to_path_buf()
    }
    pub fn busy(&self) -> Option<String> {
        self.job
            .as_ref()
            .map(|j| format!("{} · {:.1}s", j.label, j.started.elapsed().as_secs_f32()))
    }
    pub fn note(&mut self, label: &str, message: impl Into<String>, error: bool) {
        self.entries.push(Entry {
            label: label.into(),
            message: message.into(),
            error,
        });
        if self.entries.len() > 80 {
            self.entries.remove(0);
        }
    }
    pub fn open(&mut self, path: PathBuf) {
        if self.job.is_some() {
            self.note("En curso", "Espera antes de abrir otro laboratorio.", true);
            return;
        }
        if self.dirty {
            self.note(
                "Pendiente",
                "Guarda con /save antes de abrir otro laboratorio.",
                true,
            );
            return;
        }
        match path
            .canonicalize()
            .map_err(anyhow::Error::from)
            .and_then(|p| LabReport::load_json5(&p).map(|r| (p, r)))
        {
            Ok((p, r)) => {
                self.report = r;
                self.path = Some(p);
                self.selected = 0;
                self.scroll = 0;
                self.refresh_artifacts();
                self.note(
                    "Laboratorio",
                    "Documentos cargados. Revisa la guía y sus actividades.",
                    false,
                );
            }
            Err(e) => self.note("No se pudo abrir", e.to_string(), true),
        }
    }
    fn refresh_artifacts(&mut self) {
        self.guide = std::fs::read_to_string(self.base().join("documentos/guia.txt"))
            .unwrap_or_else(|_| {
                self.report
                    .workflow
                    .guide
                    .as_ref()
                    .and_then(|guide| {
                        let path = self.base().join(guide);
                        if matches!(
                            path.extension().and_then(|e| e.to_str()),
                            Some("txt" | "md")
                        ) {
                            std::fs::read_to_string(path).ok()
                        } else {
                            None
                        }
                    })
                    .unwrap_or_default()
            });
        self.evidence = std::fs::read_dir(self.base().join("evidencias"))
            .map(|entries| {
                entries
                    .flatten()
                    .map(|e| e.path())
                    .filter(|p| p.extension().and_then(|e| e.to_str()) == Some("json"))
                    .collect()
            })
            .unwrap_or_default();
        self.evidence.sort();
    }
    fn save(&mut self) -> bool {
        let Some(path) = &self.path else {
            self.note(
                "Sin laboratorio",
                "Crea con /new ruta o abre con /open archivo.json5",
                true,
            );
            return false;
        };
        match self.report.save_json5(path) {
            Ok(()) => {
                self.dirty = false;
                true
            }
            Err(e) => {
                self.note("Error al guardar", e.to_string(), true);
                false
            }
        }
    }
    fn start(&mut self, label: &str, args: Vec<String>) {
        if self.job.is_some() {
            self.note(
                "En curso",
                "Espera a que termine la operación actual.",
                true,
            );
            return;
        }
        let mut command = crate::workflow::captured(&args);
        match command.spawn() {
            Ok(mut child) => {
                let stdout = child.stdout.take().unwrap();
                let stderr = child.stderr.take().unwrap();
                let (sender, receiver) = mpsc::channel();
                let tx = sender.clone();
                let output = std::thread::spawn(move || {
                    for line in BufReader::new(stdout).lines().map_while(Result::ok) {
                        let _ = tx.send(JobEvent::Line(line));
                    }
                });
                let tx = sender.clone();
                let errors = std::thread::spawn(move || {
                    for line in BufReader::new(stderr).lines().map_while(Result::ok) {
                        let _ = tx.send(JobEvent::Line(line));
                    }
                });
                std::thread::spawn(move || {
                    let ok = child.wait().map(|s| s.success()).unwrap_or(false);
                    let _ = output.join();
                    let _ = errors.join();
                    let _ = sender.send(JobEvent::Done(ok));
                });
                self.logs.clear();
                self.job = Some(Job {
                    receiver,
                    started: Instant::now(),
                    label: label.into(),
                });
                self.note(label, "Operación iniciada. Puedes seguir navegando.", false);
            }
            Err(e) => self.note("No se pudo iniciar", e.to_string(), true),
        }
    }
    fn poll_job(&mut self) {
        let events: Vec<_> = self
            .job
            .as_ref()
            .map(|j| j.receiver.try_iter().collect())
            .unwrap_or_default();
        for event in events {
            match event {
                JobEvent::Line(line) => {
                    self.logs.push(line);
                    if self.logs.len() > 2000 {
                        self.logs.remove(0);
                    }
                }
                JobEvent::Done(ok) => {
                    let label = self.job.take().map(|j| j.label).unwrap_or_default();
                    self.note(
                        &label,
                        if ok {
                            "Completado. Los archivos y registros están disponibles."
                        } else {
                            "Terminó con errores. Revisa el registro inferior."
                        },
                        !ok,
                    );
                    self.refresh_artifacts();
                    self.scan();
                    if ok {
                        // init prints an absolute file path; only open the file actually created.
                        if let Some(p) = self
                            .logs
                            .iter()
                            .find_map(|l| l.strip_prefix("Creado: ").map(PathBuf::from))
                        {
                            self.open(p);
                        }
                    }
                }
            }
        }
    }
    pub fn filtered_commands(&self) -> Vec<usize> {
        let q = self.palette_query.to_lowercase();
        COMMANDS
            .iter()
            .enumerate()
            .filter(|(_, (a, b))| format!("{a} {b}").to_lowercase().contains(&q))
            .map(|(i, _)| i)
            .collect()
    }
    pub fn count(&self) -> usize {
        match self.view {
            View::Overview => {
                if self.path.is_none() {
                    self.labs.len()
                } else {
                    0
                }
            }
            View::Sections => self.report.secciones.len(),
            View::Tasks => self.report.workflow.tasks.len(),
            View::Evidence => self.evidence.len(),
            _ => 0,
        }
    }
    pub fn submit(&mut self) {
        let line = std::mem::take(&mut self.input);
        let line = line.trim();
        if line.is_empty() {
            return;
        }
        let (cmd, arg) = line.split_once(' ').unwrap_or((line, ""));
        let arg = arg.trim();
        if self.job.is_some() && !matches!(cmd, "/help" | "/files") {
            self.note(
                "En curso",
                "La operación actual debe terminar antes de cambiar o ejecutar el laboratorio.",
                true,
            );
            return;
        }
        match cmd {
            "/new" if !arg.is_empty() => {
                if self.dirty { self.note("Pendiente", "Guarda el laboratorio actual antes de crear otro.", true); return; }
                self.start("Nuevo laboratorio", vec!["init".into(), arg.into()]);
            }
            "/open" if !arg.is_empty() => self.open(PathBuf::from(arg)),
            "/save" => { if self.save() {self.note("Guardado", "Contenido actualizado en lab.json5", false);} },
            "/set" => {
                if self.path.is_none() { self.note("Sin laboratorio", "Primero usa /new o /open.", true); return; }
                let (field, value) = arg.split_once(' ').unwrap_or((arg, ""));
                match field {
                    "titulo" => self.report.meta.titulo = value.into(), "curso" => self.report.meta.curso = value.into(),
                    "numero" => self.report.meta.lab_numero = value.into(), "periodo" => self.report.meta.periodo = value.into(),
                    "ciclo" => self.report.meta.ciclo = value.into(), "fecha" => self.report.meta.fecha = value.into(),
                    "hora" => self.report.meta.hora_entrega = value.into(), "docente" => self.report.portada.docente = value.into(),
                    "integrantes" => self.report.portada.integrantes = value.split(';').map(|s|s.trim().into()).collect(),
                    "cui" => self.report.portada.cui = value.into(), "grupo" => self.report.portada.grupo = value.into(),
                    "lenguaje" => self.report.workflow.language = value.into(),
                    _ => {self.note("Campo desconocido", "titulo, curso, numero, periodo, ciclo, fecha, hora, docente, integrantes, cui, grupo, lenguaje", true); return;}
                }
                self.dirty = true; self.note("Información básica", format!("{field}: {value}"), false);
            }
            "/task" => {
                if self.path.is_none() { self.note("Sin laboratorio", "Primero usa /new o /open.", true); return; }
                let Some((id, command)) = arg.split_once(' ') else {self.note("Actividad", "Uso: /task id comando fish", true); return;};
                if id.chars().any(|c| !c.is_ascii_alphanumeric() && c!='_' && c!='-') || self.report.workflow.tasks.iter().any(|t|t.id==id) {
                    self.note("Actividad inválida", "Usa un ID único con letras, números, guiones o guion bajo.", true); return;
                }
                self.report.workflow.tasks.push(Task {id:id.into(), command:command.into(), steps:vec![], cwd:".".into(), capture:true, capture_compilation:false, capture_pages:true, timeout:120, sources:vec![], outputs:vec![]});
                self.dirty = true; self.view=View::Tasks; self.selected=self.report.workflow.tasks.len()-1;
            }
            "/text" => {
                let Some((id, content))=arg.split_once(' ') else {self.note("Contenido", "Uso: /text resueltos Texto del informe", true);return;};
                if let Some(section)=self.report.secciones.iter_mut().find(|s|s.id==id) {
                    section.bloques.push(Bloque::Texto{contenido:content.into()}); self.dirty=true;
                } else {self.note("Sección desconocida", "Usa resueltos, propuestos, cuestionario o conclusiones.",true);}
            }
            "/guide" if !arg.is_empty() => {
                if !self.save() {return;}
                let guide=PathBuf::from(arg);
                let result=(|| -> Result<PathBuf> {
                    let dest=self.base().join("documentos").join(guide.file_name().ok_or_else(||anyhow::anyhow!("Ruta inválida"))?);
                    std::fs::create_dir_all(dest.parent().unwrap())?;
                    if guide.canonicalize()? != dest.canonicalize().unwrap_or(dest.clone()) {std::fs::copy(&guide,&dest)?;}
                    Ok(dest)
                })();
                match result {
                    Ok(dest)=>{self.report.workflow.guide=Some(dest.strip_prefix(self.base()).unwrap_or(&dest).to_string_lossy().into()); self.dirty=true; self.save();
                        self.start("Leer guía",vec!["extract".into(),dest.to_string_lossy().into(),"--out".into(),self.base().join("documentos/guia.txt").to_string_lossy().into()]);self.view=View::Guide;},
                    Err(e)=>self.note("No se pudo importar",e.to_string(),true),
                }
            }
            "/run" => {
                let task=if arg.is_empty(){self.report.workflow.tasks.get(self.selected).map(|t|t.id.clone())}else{Some(arg.into())};
                if let Some(task)=task {if self.save(){self.start("Ejecución real",vec!["run".into(),self.path.as_ref().unwrap().to_string_lossy().into(),"--task".into(),task]);}}
                else {self.note("Sin actividad", "Añade una con /task id comando",true);}
            }
            "/validate" => {if self.save(){self.start("Validación",vec!["validate".into(),self.path.as_ref().unwrap().to_string_lossy().into()]);}},
            "/export" | "/draft" => {if self.save(){let mut args=vec!["render".into(),self.path.as_ref().unwrap().to_string_lossy().into(),"--format".into(),"both".into()];if cmd=="/draft"{args.push("--draft".into());}self.start("Generar informe",args);}},
            "/edit" => {if self.save(){self.edit_requested=true;}},
            "/files" => {if let Err(e)=std::process::Command::new("xdg-open").arg(self.base()).stdout(Stdio::null()).stderr(Stdio::null()).spawn(){self.note("No se pudo abrir",e.to_string(),true);}},
            "/doctor" => self.start("Diagnóstico", vec!["doctor".into()]),
            "/help" => {self.view=View::Help;self.selected=0;self.scroll=0;},
            "/quit" => {if self.dirty {self.note("Cambios pendientes", "Usa /save antes de salir.",true);}else{self.should_quit=true;}},
            _ => self.note("Comando", "Ctrl+P abre las acciones. /help muestra ejemplos. El contenido lo prepara el agente mediante la skill incluida.", false),
        }
    }
    fn key(&mut self, code: KeyCode, modifiers: KeyModifiers) {
        if modifiers.contains(KeyModifiers::CONTROL) {
            match code {
                KeyCode::Char('c') => {
                    if self.job.is_some() {
                        self.note(
                            "Operación activa",
                            "Espera a que termine antes de cerrar.",
                            true,
                        );
                    } else if self.dirty {
                        self.note(
                            "Cambios pendientes",
                            "Guarda con Ctrl+S antes de salir.",
                            true,
                        );
                    } else {
                        self.should_quit = true;
                    }
                }
                KeyCode::Char('p') => {
                    self.palette = !self.palette;
                    self.palette_query.clear();
                    self.palette_selected = 0;
                }
                KeyCode::Char('s') if self.job.is_none() => {
                    if self.save() {
                        self.note("Guardado", "Laboratorio actualizado.", false);
                    }
                }
                KeyCode::Char('b') => self.sidebar = !self.sidebar,
                KeyCode::Char('u') if self.palette => {
                    self.palette_query.clear();
                    self.palette_selected = 0;
                }
                KeyCode::Char('u') => self.input.clear(),
                KeyCode::Char('1') => {
                    self.view = View::Overview;
                    self.selected = 0;
                    self.scroll = 0;
                }
                KeyCode::Char('2') => {
                    self.view = View::Sections;
                    self.selected = 0;
                    self.scroll = 0;
                }
                KeyCode::Char('3') => {
                    self.view = View::Tasks;
                    self.selected = 0;
                    self.scroll = 0;
                }
                KeyCode::Char('4') => {
                    self.view = View::Evidence;
                    self.selected = 0;
                    self.scroll = 0;
                }
                KeyCode::Char('5') => {
                    self.view = View::Guide;
                    self.selected = 0;
                    self.scroll = 0;
                }
                _ => {}
            }
            return;
        }
        if self.palette {
            match code {
                KeyCode::Esc => self.palette = false,
                KeyCode::Up => self.palette_selected = self.palette_selected.saturating_sub(1),
                KeyCode::Down => {
                    self.palette_selected = (self.palette_selected + 1)
                        .min(self.filtered_commands().len().saturating_sub(1))
                }
                KeyCode::Char(c) => {
                    self.palette_query.push(c);
                    self.palette_selected = 0;
                }
                KeyCode::Backspace => {
                    self.palette_query.pop();
                    self.palette_selected = 0;
                }
                KeyCode::Enter => {
                    if let Some(i) = self.filtered_commands().get(self.palette_selected) {
                        self.input = COMMANDS[*i].0.into();
                        self.palette = false;
                        if !self.input.ends_with(' ') {
                            self.submit();
                        }
                    }
                }
                _ => {}
            }
            return;
        }
        match code {
            KeyCode::Char(c) => self.input.push(c),
            KeyCode::Backspace => {
                self.input.pop();
            }
            KeyCode::Enter => {
                if self.input.is_empty() && self.view == View::Overview && self.path.is_none() {
                    if let Some(path) = self.labs.get(self.selected) {
                        self.open(path.clone());
                    }
                } else {
                    self.submit();
                }
            }
            KeyCode::Up => {
                self.selected = self.selected.saturating_sub(1);
                self.scroll = 0;
            }
            KeyCode::Down => {
                self.selected = (self.selected + 1).min(self.count().saturating_sub(1));
                self.scroll = 0;
            }
            KeyCode::PageDown => self.scroll = self.scroll.saturating_add(10),
            KeyCode::PageUp => self.scroll = self.scroll.saturating_sub(10),
            KeyCode::Esc => {
                self.input.clear();
                self.view = View::Overview;
                self.selected = 0;
                self.scroll = 0;
            }
            KeyCode::Tab => {
                let views = [
                    View::Overview,
                    View::Sections,
                    View::Tasks,
                    View::Evidence,
                    View::Guide,
                ];
                let i = views.iter().position(|v| *v == self.view).unwrap_or(0);
                self.view = views[(i + 1) % views.len()];
                self.selected = 0;
                self.scroll = 0;
            }
            _ => {}
        }
    }
    pub fn run<B: Backend>(&mut self, terminal: &mut Terminal<B>) -> Result<()> {
        loop {
            self.poll_job();
            terminal.draw(|f| crate::ui::draw(f, self))?;
            if self.should_quit {
                break;
            }
            if self.edit_requested {
                self.edit_requested = false;
                crossterm::terminal::disable_raw_mode()?;
                crossterm::execute!(std::io::stdout(), crossterm::terminal::LeaveAlternateScreen)?;
                let editor = std::env::var("EDITOR").unwrap_or_else(|_| "nano".into());
                // An executable name/path, not a shell command, so filenames stay literal.
                let result = std::process::Command::new(editor)
                    .arg(self.path.as_ref().unwrap())
                    .status();
                crossterm::terminal::enable_raw_mode()?;
                crossterm::execute!(std::io::stdout(), crossterm::terminal::EnterAlternateScreen)?;
                terminal.clear()?;
                match result {
                    Ok(s) if s.success() => self.open(self.path.clone().unwrap()),
                    Ok(s) => self.note("Editor", format!("Terminó: {s}"), true),
                    Err(e) => self.note("Editor", e.to_string(), true),
                }
            }
            if event::poll(Duration::from_millis(80))? {
                match event::read()? {
                    Event::Key(k) if k.kind != KeyEventKind::Release => {
                        self.key(k.code, k.modifiers)
                    }
                    Event::Paste(s) => {
                        if self.palette {
                            self.palette_query.push_str(&s.replace(['\n', '\r'], " "));
                            self.palette_selected = 0;
                        } else {
                            self.input.push_str(&s.replace(['\n', '\r'], " "));
                        }
                    }
                    _ => {}
                }
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn commands_preserve_workflow_and_reject_duplicate_tasks() {
        let mut app = App::new();
        app.open(crate::workflow::root().join("examples/python/lab.json5"));
        let source = app.report.workflow.tasks[0].sources.clone();
        app.input = "/set curso Curso de prueba".into();
        app.submit();
        assert_eq!(app.report.meta.curso, "Curso de prueba");
        assert!(app.dirty);
        assert_eq!(app.report.workflow.tasks[0].sources, source);
        app.input = "/task e01 echo duplicate".into();
        app.submit();
        assert_eq!(app.report.workflow.tasks.len(), 1);
        app.input = "/task e02 python3 src/interpolacion.py".into();
        app.submit();
        assert_eq!(app.report.workflow.tasks.len(), 2);
        assert!(app.report.workflow.tasks[1].capture);
        app.input = "/text conclusiones Resultado observado".into();
        app.submit();
        assert!(
            matches!(app.report.secciones[3].bloques.last(),Some(Bloque::Texto{contenido}) if contenido=="Resultado observado")
        );
    }
    #[test]
    fn palette_indices_match_filtered_commands() {
        let mut app = App::new();
        app.palette = true;
        app.palette_query = "borrador".into();
        let filtered = app.filtered_commands();
        assert_eq!(filtered.len(), 1);
        assert_eq!(COMMANDS[filtered[0]].0, "/draft");
        app.key(KeyCode::Enter, KeyModifiers::NONE);
        assert!(!app.palette);
        assert!(app.entries.last().unwrap().error); // no lab loaded
    }
}
