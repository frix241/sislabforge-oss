#!/usr/bin/env python3
"""Compatibility entrypoint for the unified student report renderer."""
import argparse
from labforge import ROOT, load
from student_report import build
from pathlib import Path

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', required=True)
    p.add_argument('--template', default=str(ROOT / 'assets/templates/estudiante.docx'))
    p.add_argument('--out', required=True)
    p.add_argument('--base-dir')
    a = p.parse_args()
    build(load(a.input), a.template, a.out, a.base_dir or Path(a.input).resolve().parent)
    print('DOCX: ' + a.out)
