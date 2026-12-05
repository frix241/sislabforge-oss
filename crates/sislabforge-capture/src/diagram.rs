//! Render Mermaid diagrams to PNG via mmdc if available.

use anyhow::{Context, Result};
use std::path::Path;
use std::process::Command;

pub fn render_mermaid(mermaid: &str, output: &Path) -> Result<()> {
    let tmp = std::env::temp_dir().join("sislabforge_diagram.mmd");
    std::fs::write(&tmp, mermaid).context("write mmd")?;
    if Command::new("mmdc").arg("--version").output().is_ok() {
        let status = Command::new("mmdc")
            .arg("-i").arg(&tmp)
            .arg("-o").arg(output)
            .status()
            .context("run mmdc")?;
        if status.success() { return Ok(()); }
    }
    anyhow::bail!("mmdc not available or failed")
}