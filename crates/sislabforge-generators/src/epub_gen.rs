//! Generate EPUB 3 from a LabReport.

use anyhow::{Context, Result};
use sislabforge_core::LabReport;
use std::io::Write;
use std::path::Path;
use zip::ZipWriter;
use zip::write::SimpleFileOptions as FileOptions;

pub fn generate_epub(report: &LabReport, out: &Path) -> Result<()> {
    let file = std::fs::File::create(out).context("create epub")?;
    let mut zip = ZipWriter::new(file);
    let opts = FileOptions::default().compression_method(zip::CompressionMethod::Deflated);

    // mimetype (must be first, uncompressed)
    let opts0 = FileOptions::default().compression_method(zip::CompressionMethod::Stored);
    zip.start_file("mimetype", opts0)?;
    zip.write_all(b"application/epub+zip")?;

    // container.xml
    zip.start_file("META-INF/container.xml", opts)?;
    zip.write_all(br#"<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"#)?;

    // XHTML chapter reuses the same semantic student-report template as HTML.
    let mut html = crate::text_gen::generate_html(report);
    html = html.replacen("<!doctype html>", "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<!DOCTYPE html>", 1);
    html = html.replacen("<html lang=\"es\">", "<html xmlns=\"http://www.w3.org/1999/xhtml\" lang=\"es\">", 1);
    html = html.replace("<meta charset=\"utf-8\">", "<meta charset=\"utf-8\"/>");
    html = html.replace("<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">", "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"/>");
    html = html.replace("<br>", "<br/>");
    zip.start_file("OEBPS/chapter.xhtml", opts)?;
    zip.write_all(html.as_bytes())?;

    // content.opf
    let opf = format!(r#"<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>{}</dc:title>
    <dc:language>{}</dc:language>
    <dc:identifier id="bookid">sislabforge-001</dc:identifier>
  </metadata>
  <manifest>
    <item id="chap" href="chapter.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine><itemref idref="chap"/></spine>
</package>"#, report.meta.titulo, report.meta.idioma);
    zip.start_file("OEBPS/content.opf", opts)?;
    zip.write_all(opf.as_bytes())?;

    zip.finish().context("finish epub")?;
    Ok(())
}

