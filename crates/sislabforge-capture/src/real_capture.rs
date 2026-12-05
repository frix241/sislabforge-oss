//! Real terminal/GUI capture orchestration (grim, scrot, etc.)

use anyhow::{Context, Result};
use std::path::Path;
use std::process::Command;

pub fn capture_region(output: &Path, geometry: Option<&str>) -> Result<()> {
    // Interactive selection if no geometry provided
    let geom = match geometry {
        Some(g) => Some(g.to_string()),
        None => {
            // Try slurp (Wayland)
            if let Ok(out) = Command::new("slurp").output() {
                if out.status.success() {
                    Some(String::from_utf8_lossy(&out.stdout).trim().to_string())
                } else { None }
            } else if let Ok(out) = Command::new("slop").arg("-f").arg("%g").output() {
                if out.status.success() {
                    Some(String::from_utf8_lossy(&out.stdout).trim().to_string())
                } else { None }
            } else {
                None
            }
        }
    };

    // Try grim (Wayland)
    if Command::new("grim").arg("--version").output().is_ok() {
        let mut cmd = Command::new("grim");
        if let Some(g) = &geom { cmd.arg("-g").arg(g); }
        cmd.arg(output);
        let status = cmd.status().context("grim")?;
        if status.success() { return Ok(()); }
    }
    // Try scrot (X11)
    if Command::new("scrot").arg("--version").output().is_ok() {
        let status = Command::new("scrot").arg(output).status().context("scrot")?;
        if status.success() { return Ok(()); }
    }
    anyhow::bail!("no capture tool found (grim/scrot)")
}