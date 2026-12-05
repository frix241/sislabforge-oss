//! Simulated terminal rendering: text/ANSI -> PNG.

use ab_glyph::{FontRef, PxScale};
use anyhow::{Context, Result};
use image::{Rgb, RgbImage};
use imageproc::drawing::draw_text_mut;
use std::path::Path;

#[derive(Debug, Clone)]
pub struct TermOpts {
    pub cols: u32,
    pub rows: u32,
    pub font_size: f32,
    pub theme: String,
    pub prompt: String,
}

impl Default for TermOpts {
    fn default() -> Self {
        Self {
            cols: 100,
            rows: 30,
            font_size: 14.0,
            theme: "dracula".into(),
            prompt: "user@lab:~$".into(),
        }
    }
}

pub fn render_terminal(lines: &[String], output: &Path, opts: &TermOpts) -> Result<()> {
    // Legacy renderer: resolve a runtime font rather than binding the build to one host.
    let font_path = if let Some(path) = std::env::var_os("SISLABFORGE_MONO_FONT") {
        std::path::PathBuf::from(path)
    } else {
        let output = std::process::Command::new("fc-match")
            .args(["-f", "%{file}", "monospace"])
            .output()
            .context("fc-match: define SISLABFORGE_MONO_FONT si fontconfig no está disponible")?;
        anyhow::ensure!(
            output.status.success(),
            "No se encontró una fuente monoespaciada"
        );
        std::path::PathBuf::from(String::from_utf8_lossy(&output.stdout).trim().to_owned())
    };
    let font_bytes = std::fs::read(&font_path).context("leer fuente monoespaciada")?;
    let font = FontRef::try_from_slice(&font_bytes).context("font")?;
    let scale = PxScale::from(opts.font_size);

    let char_w = opts.font_size * 0.6;
    let line_h = opts.font_size * 1.3;
    let width = (opts.cols as f32 * char_w) as u32 + 20;
    let height = ((lines.len().max(1) as f32) * line_h) as u32 + 20;
    let height = height.min(opts.rows as u32 * (opts.font_size * 1.3) as u32 + 20);

    let mut img = RgbImage::new(width, height);
    let bg = Rgb([0x1e, 0x1e, 0x2e]);
    for p in img.pixels_mut() {
        *p = bg;
    }

    let fg = Rgb([0xf8, 0xf8, 0xf2]);
    let mut y = 10i32;
    for line in lines {
        draw_text_mut(&mut img, fg, 10, y, scale, &font, line);
        y += line_h as i32;
    }

    img.save(output).context("save png")?;
    Ok(())
}

pub fn run_pty(cmd: &str, args: &[&str]) -> Result<Vec<String>> {
    use portable_pty::{native_pty_system, CommandBuilder, PtySize};
    let pty_system = native_pty_system();
    let pair = pty_system.openpty(PtySize {
        rows: 24,
        cols: 120,
        pixel_width: 0,
        pixel_height: 0,
    })?;
    let mut cmd_builder = CommandBuilder::new(cmd);
    for a in args {
        cmd_builder.arg(*a);
    }
    let mut child = pair.slave.spawn_command(cmd_builder)?;
    drop(pair.slave);
    let mut reader = pair.master.try_clone_reader()?;
    let mut buf = [0u8; 4096];
    let mut out = String::new();
    use std::io::Read;
    loop {
        match reader.read(&mut buf) {
            Ok(0) => break,
            Ok(n) => out.push_str(&String::from_utf8_lossy(&buf[..n])),
            Err(_) => break,
        }
    }
    let _ = child.wait();
    Ok(out.lines().map(|s| s.to_string()).collect())
}
