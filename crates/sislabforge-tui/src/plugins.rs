//! Simple external plugin runner.

use std::io::Write;
use std::process::{Command, Stdio};

pub fn run_plugin(name: &str, input: &str) -> Result<String, String> {
    let candidates = [
        format!("plugins/{}.sh", name),
        format!("plugins/{}.py", name),
        format!(
            "{}/.config/sislabforge/plugins/{}.sh",
            std::env::var("HOME").unwrap_or_default(),
            name
        ),
        format!(
            "{}/.config/sislabforge/plugins/{}.py",
            std::env::var("HOME").unwrap_or_default(),
            name
        ),
    ];
    for path in &candidates {
        if std::path::Path::new(path).exists() {
            let mut child = Command::new(path)
                .stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .stderr(Stdio::piped())
                .spawn()
                .map_err(|e| e.to_string())?;
            if let Some(mut stdin) = child.stdin.take() {
                let _ = stdin.write_all(input.as_bytes());
            }
            let out = child.wait_with_output().map_err(|e| e.to_string())?;
            if out.status.success() {
                return Ok(String::from_utf8_lossy(&out.stdout).to_string());
            } else {
                return Err(String::from_utf8_lossy(&out.stderr).to_string());
            }
        }
    }
    Err(format!("Plugin '{}' not found", name))
}
