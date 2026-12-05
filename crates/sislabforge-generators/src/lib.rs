//! sislabforge-generators: DOCX (docx-rs), PDF (Typst), HTML, MD, LaTeX, Typst.

use std::path::{Path, PathBuf};

pub mod docx_gen;
pub mod pdf_gen;
pub mod text_gen;
pub mod epub_gen;
pub mod student_typst;

pub use docx_gen::generate_docx;
pub use pdf_gen::generate_pdf;
pub use text_gen::{generate_markdown, generate_latex, generate_typst, generate_html};
pub use epub_gen::generate_epub;
pub use student_typst::{compile_pdf as compile_student_pdf, generate_source as generate_student_typst_source};

pub fn labels(lang: &str) -> (&'static str, &'static str, &'static str, &'static str, &'static str) {
    // (figura, tabla, listado, referencias, anexo)
    match lang {
        "en" => ("Figure", "Table", "Listing", "REFERENCES", "APPENDIX"),
        _ => ("Figura", "Tabla", "Listado", "REFERENCIAS", "ANEXO"),
    }
}

pub fn output_path(base: &Path, name: &str, ext: &str) -> PathBuf {
    let mut p = base.to_path_buf();
    p.push(format!("{}.{}", name, ext));
    p
}