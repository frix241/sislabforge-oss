//! sislabforge-capture: code screenshots (silicon), terminal sim, real captures.

use anyhow::{Context, Result};
use std::path::{Path, PathBuf};
use std::process::Command;

pub mod silicon;
pub mod terminal_sim;
pub mod real_capture;
pub mod math;
pub mod diagram;

pub use silicon::render_code;
pub use terminal_sim::render_terminal;
pub use real_capture::capture_region;

/// Ensure output dir exists.
pub fn ensure_dir(p: &Path) -> Result<()> {
    std::fs::create_dir_all(p).context("create dir")
}