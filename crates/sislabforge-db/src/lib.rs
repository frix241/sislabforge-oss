//! SQLite persistence for projects, profiles, styles.

use anyhow::{Context, Result};
use rusqlite::{Connection, params};
use sislabforge_core::LabReport;
use std::path::PathBuf;

pub struct Db {
    conn: Connection,
}

impl Db {
    pub fn open(path: &PathBuf) -> Result<Self> {
        if let Some(parent) = path.parent() { std::fs::create_dir_all(parent)?; }
        let conn = Connection::open(path).context("open db")?;
        let db = Self { conn };
        db.init()?;
        Ok(db)
    }

    fn init(&self) -> Result<()> {
        self.conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                path TEXT NOT NULL,
                data TEXT NOT NULL,
                updated TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                kind TEXT NOT NULL,
                data TEXT NOT NULL
            );"
        ).context("init schema")?;
        Ok(())
    }

    pub fn save_project(&self, name: &str, path: &str, report: &LabReport) -> Result<()> {
        let data = serde_json::to_string(report)?;
        let now = chrono::Utc::now().to_rfc3339();
        self.conn.execute(
            "INSERT INTO projects (name, path, data, updated) VALUES (?1, ?2, ?3, ?4)
             ON CONFLICT(id) DO NOTHING",
            params![name, path, data, now],
        )?;
        Ok(())
    }

    pub fn load_project(&self, name: &str) -> Result<Option<LabReport>> {
        let mut stmt = self.conn.prepare("SELECT data FROM projects WHERE name = ?1 LIMIT 1")?;
        let mut rows = stmt.query(params![name])?;
        if let Some(row) = rows.next()? {
            let data: String = row.get(0)?;
            let r: LabReport = serde_json::from_str(&data)?;
            Ok(Some(r))
        } else {
            Ok(None)
        }
    }

    pub fn list_projects(&self) -> Result<Vec<String>> {
        let mut stmt = self.conn.prepare("SELECT name FROM projects ORDER BY updated DESC")?;
        let rows = stmt.query_map([], |r| r.get(0))?;
        let mut out = Vec::new();
        for r in rows { out.push(r?); }
        Ok(out)
    }
}

pub fn default_db_path() -> PathBuf {
    dirs::data_dir().unwrap_or_else(|| PathBuf::from(".")).join("sislabforge").join("sislabforge.db")
}