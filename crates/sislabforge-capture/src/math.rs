//! Render LaTeX math to PNG via Typst.

use anyhow::{Context, Result};
use std::path::Path;
use std::process::Command;

pub fn render_math(latex: &str, output: &Path) -> Result<()> {
    let tmp = std::env::temp_dir().join("sislabforge_math.typ");
    let src = format!("#set page(width: auto, height: auto, margin: 5pt)\n$ {} $\n", latex);
    std::fs::write(&tmp, src).context("write typ")?;
    let status = Command::new("typst")
        .arg("compile")
        .arg("--format")
        .arg("png")
        .arg(&tmp)
        .arg(output)
        .status()
        .context("run typst")?;
    if !status.success() {
        anyhow::bail!("typst math render failed");
    }
    Ok(())
}