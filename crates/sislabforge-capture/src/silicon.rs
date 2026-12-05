//! Render code screenshots via silicon binary.

use anyhow::{Context, Result};
use std::path::Path;
use std::process::Command;

#[derive(Debug, Clone)]
pub struct SiliconOpts {
    pub theme: String,
    pub font: String,
    pub font_size: u32,
    pub line_numbers: bool,
    pub highlight: Vec<usize>,
    pub pad_horiz: u32,
    pub pad_vert: u32,
    pub shadow: bool,
    pub window_controls: bool,
    pub background: Option<String>,
    pub language: Option<String>,
    pub extension: String,
}

impl Default for SiliconOpts {
    fn default() -> Self {
        Self {
            theme: "Dracula".into(),
            font: "JetBrainsMono Nerd Font".into(),
            font_size: 14,
            line_numbers: true,
            highlight: vec![],
            pad_horiz: 0,
            pad_vert: 0,
            shadow: false,
            window_controls: false,
            background: None,
            language: None,
            extension: "cpp".into(),
        }
    }
}

/// Render a source file (or inline code written to temp) to PNG using silicon.
pub fn render_code(input: &str, is_file: bool, output: &Path, opts: &SiliconOpts) -> Result<()> {
    // If inline code, write to temp file
    let lang = opts.language.clone().unwrap_or_else(|| {
        if is_file {
            let ext = Path::new(input).extension().and_then(|e| e.to_str()).unwrap_or("");
            match ext {
                "rs" => "Rust",
                "cpp" | "h" | "hpp" | "cc" | "cxx" => "C++",
                "c" => "C",
                "py" => "Python",
                "json" | "json5" => "JSON",
                "md" => "Markdown",
                "toml" => "TOML",
                "yaml" | "yml" => "YAML",
                "js" => "JavaScript",
                "ts" => "TypeScript",
                "java" => "Java",
                "go" => "Go",
                "sh" => "Bash",
                "html" => "HTML",
                "css" => "CSS",
                "sql" => "SQL",
                _ => "C++",
            }.to_string()
        } else {
            "C++".to_string()
        }
    });

    let input_path = if is_file {
        Path::new(input).to_path_buf()
    } else {
        let tmp = std::env::temp_dir().join(format!("sislabforge_code.{}", opts.extension));
        std::fs::write(&tmp, input)?;
        tmp
    };

    let mut cmd = Command::new("silicon");
    cmd.arg(&input_path).arg("-o").arg(output);
    cmd.arg("--theme").arg(&opts.theme);
    cmd.arg("--font").arg(format!("{}={}", opts.font, opts.font_size));
    cmd.arg("-l").arg(&lang);
    if opts.line_numbers {
        // silicon uses -l for language, line numbers default on; use --no-line-number to hide
    } else {
        cmd.arg("--no-line-number");
    }
    if !opts.highlight.is_empty() {
        let hl: Vec<String> = opts.highlight.iter().map(|n| n.to_string()).collect();
        cmd.arg("--highlight-lines").arg(hl.join(","));
    }
    cmd.arg("--pad-horiz").arg(opts.pad_horiz.to_string());
    cmd.arg("--pad-vert").arg(opts.pad_vert.to_string());
    if opts.shadow {
        cmd.arg("--shadow-blur-radius").arg("10");
    }
    if !opts.window_controls {
        cmd.arg("--no-window-controls");
    }
    if let Some(bg) = &opts.background {
        cmd.arg("--background").arg(bg);
    }

    let status = cmd.status().context("run silicon")?;
    if !status.success() {
        anyhow::bail!("silicon failed with status {}", status);
    }
    Ok(())
}