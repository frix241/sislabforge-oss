"""Render source at a consistent print scale. These images are not terminal evidence."""
import hashlib
import io
from pathlib import Path
import textwrap

CODE_DPI = 180
CODE_FONT_PIXELS = 24


def render_code(source, out_dir, filename=None, language=None):
    from pygments import highlight
    from pygments.lexers import get_lexer_by_name, get_lexer_for_filename, TextLexer
    from pygments.formatters import ImageFormatter
    from pygments.util import ClassNotFound
    from PIL import Image
    try:
        lexer = get_lexer_for_filename(filename, source) if filename else get_lexer_by_name(language or 'text')
    except ClassNotFound:
        lexer = TextLexer()
    lines = [part for line in source.expandtabs(4).splitlines() for part in
             (textwrap.wrap(line, width=95, replace_whitespace=False, drop_whitespace=False) or [''])]
    pages = [lines[i:i+32] for i in range(0,len(lines),32)] or [[' ']]
    key=hashlib.sha256((source+'|'+lexer.name+'|monokai-print-scale-v2').encode()).hexdigest()[:20]
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    rendered=[]
    for page in pages:
        formatter=ImageFormatter(style='monokai',font_name='DejaVu Sans Mono',font_size=CODE_FONT_PIXELS,
                                 line_numbers=False,image_pad=24,line_pad=4)
        with Image.open(io.BytesIO(highlight('\n'.join(page)+'\n',lexer,formatter))) as image:
            rendered.append(image.convert('RGB'))
    # Same canvas width across parts of one listing: a trailing brace stays one
    # line high, rather than becoming a full-page square when placed in Word.
    width=max(image.width for image in rendered)
    paths=[]
    for i,image in enumerate(rendered,1):
        canvas=Image.new('RGB',(width,image.height),'#272822')
        canvas.paste(image,(0,0))  # native pixels, no resampling or enlargement
        path=out_dir/f'code-{key}-{i:02d}.png'
        canvas.save(path,dpi=(CODE_DPI,CODE_DPI));paths.append(path)
    return paths
