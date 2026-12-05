use anyhow::{bail, Context, Result};
use clap::Parser;
use std::path::{Path, PathBuf};
mod app;
mod plugins;
mod ui;
mod workflow;

#[derive(Parser, Debug)]
#[command(
    name = "sislabforge",
    version,
    about = "Tu laboratorio, de la guía al informe · Alacritty + fish"
)]
struct Cli {
    #[arg(long)]
    input: Option<String>,
    #[arg(long, default_value = "docx")]
    format: String,
    #[arg(long)]
    out: Option<String>,
    /// Revisar dependencias y backend de captura
    #[arg(long)]
    doctor: bool,
    /// Crear un laboratorio en un directorio nuevo
    #[arg(long)]
    init: Option<String>,
    #[arg(long)]
    guide: Option<String>,
    #[arg(long, default_value = "generic")]
    language: String,
    #[arg(long, default_value = "Nueva práctica")]
    title: String,
    #[arg(long)]
    template: Option<String>,
    /// Validar sin generar
    #[arg(long)]
    validate: bool,
    /// Ejecutar una actividad declarada en workflow.tasks
    #[arg(long)]
    run_task: Option<String>,
    /// Permitir secciones y datos incompletos al generar un borrador
    #[arg(long)]
    draft: bool,
    #[arg(long)]
    batch: Option<String>,
    #[arg(long)]
    dry_run: bool,
    /// Compatibilidad: el flujo actual regenera también las evidencias dependientes
    #[arg(long)]
    no_cache: bool,
    #[arg(long)]
    capture_code: Option<String>,
    /// Ejecuta y captura en Alacritty con fish configurado
    #[arg(long)]
    capture_terminal: Option<String>,
    #[arg(long, requires = "capture_terminal")]
    capture_real_terminal: bool,
    #[arg(long)]
    capture_real: bool,
    #[arg(long)]
    geometry: Option<String>,
    #[arg(long, default_value = "captura.png")]
    capture_out: String,
    #[arg(long, default_value_t = 120)]
    timeout: u64,
    #[arg(long, default_value = ".")]
    cwd: String,
    #[arg(long, default_value = "Dracula")]
    silicon_theme: String,
    #[arg(long)]
    plugin: Option<String>,
    /// Abre la TUI con el laboratorio indicado por --input
    #[arg(long)]
    tui: bool,
}

fn generate(cli: &Cli, input: &str) -> Result<()> {
    if cli.validate || cli.dry_run {
        return workflow::run(&["validate".into(), input.into()]);
    }
    if let Some(task) = &cli.run_task {
        return workflow::run(&["run".into(), input.into(), "--task".into(), task.clone()]);
    }
    if matches!(cli.format.as_str(), "docx" | "pdf" | "both") {
        let mut args = vec![
            "render".into(),
            input.into(),
            "--format".into(),
            cli.format.clone(),
        ];
        if let Some(out) = &cli.out {
            args.extend(["--out".into(), out.clone()]);
        }
        if cli.draft {
            args.push("--draft".into());
        }
        if let Some(template) = &cli.template {
            args.extend(["--template".into(), template.clone()]);
        }
        return workflow::run(&args);
    }
    // Keep legacy DOCX untouched; native formats share the student-style PDF template.
    let report = sislabforge_core::LabReport::load_json5(Path::new(input))?;
    let base = Path::new(input)
        .canonicalize()?
        .parent()
        .unwrap()
        .to_path_buf();
    let chosen = cli
        .out
        .as_deref()
        .or(report.workflow.output_dir.as_deref())
        .unwrap_or("entrega");
    let out_dir = base.join(chosen);
    std::fs::create_dir_all(&out_dir)?;
    let name = Path::new(input)
        .file_stem()
        .context("Nombre de archivo inválido")?
        .to_string_lossy();
    if cli.format == "epub" {
        let epub = out_dir.join(format!("{name}.epub"));
        sislabforge_generators::generate_epub(&report, &epub)?;
        println!("Generado: {}", epub.display());
        let typ_path = out_dir.join(format!("{name}.typ"));
        let typ = sislabforge_generators::generate_student_typst_source(&report, &base, &out_dir)?;
        std::fs::write(&typ_path, typ)?;
        let pdf = out_dir.join(format!("{name}.epub.pdf"));
        sislabforge_generators::compile_student_pdf(&typ_path, &pdf)?;
        println!("PDF: {}", pdf.display());
        return Ok(());
    }
    let (ext, text) = match cli.format.as_str() {
        "md" => ("md", sislabforge_generators::generate_markdown(&report)),
        "html" => ("html", sislabforge_generators::generate_html(&report)),
        "latex" => ("tex", sislabforge_generators::generate_latex(&report)),
        "typst" => ("typ", sislabforge_generators::generate_student_typst_source(&report, &base, &out_dir)?),
        "epub" => unreachable!("handled above"),
        other => bail!("Formato desconocido: {other}"),
    };
    let output = out_dir.join(format!("{name}.{ext}"));
    std::fs::write(&output, text)?;
    println!("Generado: {}", output.display());
    let source = if cli.format == "typst" { output.clone() } else {
        let typ_path = out_dir.join(format!("{name}.typ"));
        let typ = sislabforge_generators::generate_student_typst_source(&report, &base, &out_dir)?;
        std::fs::write(&typ_path, typ)?;
        typ_path
    };
    let pdf = out_dir.join(format!("{name}.{}.pdf", cli.format));
    sislabforge_generators::compile_student_pdf(&source, &pdf)?;
    println!("PDF: {}", pdf.display());
    Ok(())
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    if cli.doctor {
        return workflow::run(&["doctor".into()]);
    }
    if let Some(dir) = &cli.init {
        let mut args = vec![
            "init".into(),
            dir.clone(),
            "--language".into(),
            cli.language.clone(),
            "--title".into(),
            cli.title.clone(),
        ];
        if let Some(guide) = &cli.guide {
            args.extend(["--guide".into(), guide.clone()]);
        }
        return workflow::run(&args);
    }
    if let Some(src) = &cli.capture_code {
        let opts = sislabforge_capture::silicon::SiliconOpts {
            theme: cli.silicon_theme.clone(),
            ..Default::default()
        };
        return sislabforge_capture::silicon::render_code(
            src,
            true,
            Path::new(&cli.capture_out),
            &opts,
        );
    }
    if let Some(command) = &cli.capture_terminal {
        return workflow::run(&[
            "capture".into(),
            "--command".into(),
            command.clone(),
            "--out".into(),
            cli.capture_out.clone(),
            "--cwd".into(),
            cli.cwd.clone(),
            "--timeout".into(),
            cli.timeout.to_string(),
        ]);
    }
    if cli.capture_real {
        return sislabforge_capture::real_capture::capture_region(
            Path::new(&cli.capture_out),
            cli.geometry.as_deref(),
        );
    }
    if let Some(plugin) = &cli.plugin {
        let input = cli
            .input
            .as_ref()
            .map(std::fs::read_to_string)
            .transpose()?
            .unwrap_or_default();
        println!(
            "{}",
            plugins::run_plugin(plugin, &input).map_err(anyhow::Error::msg)?
        );
        return Ok(());
    }
    if let Some(input) = &cli.input {
        if !cli.tui {
            return generate(&cli, input);
        }
    } else if cli.run_task.is_some() || cli.validate || cli.dry_run {
        bail!("Esta operación requiere --input lab.json5");
    }
    if let Some(dir) = &cli.batch {
        fn collect(dir: &Path, files: &mut Vec<PathBuf>) -> Result<()> {
            for entry in std::fs::read_dir(dir)? {
                let p = entry?.path();
                if p.is_dir() {
                    collect(&p, files)?;
                } else if matches!(p.extension().and_then(|x| x.to_str()), Some("json5")) {
                    files.push(p);
                }
            }
            Ok(())
        }
        let mut files = Vec::new();
        collect(Path::new(dir), &mut files)?;
        files.sort();
        for file in files {
            // Preserve relative directory structure to avoid overwriting equal lab names.
            let mut batch_cli = Cli::parse_from(["sislabforge"]);
            batch_cli.format = cli.format.clone();
            batch_cli.draft = cli.draft;
            batch_cli.template = cli.template.clone();
            batch_cli.out = cli.out.as_ref().map(|root| {
                std::env::current_dir()
                    .unwrap()
                    .join(root)
                    .join(
                        file.strip_prefix(dir)
                            .unwrap()
                            .parent()
                            .unwrap_or(Path::new("")),
                    )
                    .to_string_lossy()
                    .into_owned()
            });
            generate(&batch_cli, &file.to_string_lossy())?;
        }
        return Ok(());
    }
    use crossterm::event::{DisableBracketedPaste, EnableBracketedPaste};
    use crossterm::{
        execute,
        terminal::{disable_raw_mode, enable_raw_mode, EnterAlternateScreen, LeaveAlternateScreen},
    };
    struct Restore;
    impl Drop for Restore {
        fn drop(&mut self) {
            let _ = disable_raw_mode();
            let _ = execute!(
                std::io::stdout(),
                LeaveAlternateScreen,
                DisableBracketedPaste
            );
        }
    }
    enable_raw_mode()?;
    let _restore = Restore;
    execute!(
        std::io::stdout(),
        EnterAlternateScreen,
        EnableBracketedPaste
    )?;
    let mut terminal =
        ratatui::Terminal::new(ratatui::backend::CrosstermBackend::new(std::io::stdout()))?;
    let mut app = app::App::new();
    if let Some(input) = &cli.input {
        app.open(PathBuf::from(input));
    }
    app.run(&mut terminal)
}
