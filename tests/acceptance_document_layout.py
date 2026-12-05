#!/usr/bin/env python3
"""Reject upscaled code pictures and justified terminal-log substitutes in a real DOCX."""
import argparse
import io
import json
from docx import Document
from docx.oxml.ns import qn
from PIL import Image

p=argparse.ArgumentParser(description=__doc__);p.add_argument('document');args=p.parse_args()
doc=Document(args.document);bad=[]
for index,shape in enumerate(doc.inline_shapes,1):
    blip=next(shape._inline.iter(qn('a:blip')))
    part=doc.part.related_parts[blip.get(qn('r:embed'))]
    with Image.open(io.BytesIO(part.blob)) as im:
        dpi=im.width/(shape.width.cm/2.54)
        if dpi<130:bad.append({'image':index,'pixels':list(im.size),'width_cm':round(shape.width.cm,2),'effective_dpi':round(dpi,1)})
text=' '.join(n.text or '' for n in doc.element.body.iter(qn('w:t')))
result={'low_resolution_code_images':bad,'contains_terminal_text_substitute':'Salida textual observada' in text,'images':len(doc.inline_shapes)}
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(1 if bad or result['contains_terminal_text_substitute'] else 0)
