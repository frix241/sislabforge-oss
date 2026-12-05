//! One process boundary shared by interactive and non-interactive workflows.
use anyhow::{bail, Context, Result};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

pub fn root() -> PathBuf {
    if let Some(path) = std::env::var_os("SISLABFORGE_HOME") {
        return PathBuf::from(path);
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(bin) = exe.parent() {
            let installed = bin.join("../share/sislabforge");
            if installed.join("scripts/labforge.py").is_file() {
                return installed;
            }
        }
    }
    let source = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    source.canonicalize().unwrap_or(source)
}

pub fn command(args: &[String]) -> Command {
    let python = std::env::var("SISLABFORGE_PYTHON").unwrap_or_else(|_| "python3".into());
    let mut command = Command::new(python);
    command.arg(root().join("scripts/labforge.py")).args(args);
    command
}

pub fn run(args: &[String]) -> Result<()> {
    let status = command(args)
        .status()
        .context("No se pudo iniciar el motor Python")?;
    if !status.success() {
        bail!("La operación terminó con errores ({}).", status);
    }
    Ok(())
}

pub fn captured(args: &[String]) -> Command {
    let mut cmd = command(args);
    cmd.stdout(Stdio::piped()).stderr(Stdio::piped());
    cmd
}
