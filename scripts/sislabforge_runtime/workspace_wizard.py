#!/usr/bin/env python3
"""Prepare a lab from documents dropped into the portable folder; no AI provider required."""
from pathlib import Path
import re
import shutil
import unicodedata
from labforge import ROOT, init_lab, load, save, asset_inventory, capture_options


def is_template(path):
    if path.suffix.lower() != '.docx': return False
    from docx import Document
    try:
        tables=Document(path).tables
        return len(tables)==4 and len(tables[0].rows)>=7 and len(tables[1].rows)>=5
    except Exception:return False


def discover(folder):
    folder=Path(folder)
    roots=[folder, folder/'entradas']
    if (folder/'entradas').is_dir():roots += [p for p in (folder/'entradas').iterdir() if p.is_dir()]
    documents=sorted({p.resolve() for root in roots if root.is_dir() for p in root.iterdir() if p.is_file() and p.suffix.lower() in ('.pdf','.docx')})
    return {'guides':[p for p in documents if not is_template(p)],'templates':[p for p in documents if is_template(p)]}


def default_code_style(course):
    value=unicodedata.normalize('NFKD',course).encode('ascii','ignore').decode().lower().strip()
    return 'mn-gray' if value=='mn' or 'metodos numericos' in value else 'clean-image'


def course_key(course):
    value=unicodedata.normalize('NFKD',course).encode('ascii','ignore').decode().lower().strip()
    known={'mn':'MN','metodos numericos':'MN','so':'SO','sistemas operativos':'SO','to':'TO','tecnologia de objetos':'TO','tecnologia orientada a objetos':'TO'}
    return known.get(value,re.sub(r'[^a-z0-9]+','-',value).strip('-').upper())


def project_destination(folder, name, course, course_folder=None, labs_root=None):
    folder=Path(folder).resolve()
    settings=load(folder/'workspace.json') if (folder/'workspace.json').is_file() else {}
    parent=Path(labs_root or settings.get('labs_root','cursos'))
    parent=parent if parent.is_absolute() else folder/parent
    code=course_folder or course_key(course)
    if not code or code in ('.','..') or '/' in code or '\\' in code:
        raise ValueError('La carpeta del curso debe ser un solo nombre, por ejemplo SO o MN.')
    clean=unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode()
    number=re.search(r'(?i)\b(?:lab(?:oratorio)?|practica)\s*0*(\d+)\b',clean)
    if not number and clean.strip().isdigit():number=re.match(r'0*(\d+)',clean.strip())
    lab='Lab'+str(int(number.group(1))).zfill(2) if number else re.sub(r'[^a-z0-9]+','-',clean.lower()).strip('-')
    if not lab:raise ValueError('El nombre del laboratorio está vacío.')
    return (parent/code/lab).resolve()


def prepare(folder, name, guide, course, language, template=None, code_style=None, detail='completo', capture_profile=None, course_folder=None, labs_root=None):
    folder=Path(folder).resolve()
    destination=project_destination(folder,name,course,course_folder,labs_root)
    if (destination/'lab.json5').exists():raise ValueError(f'Ya existe {destination}/lab.json5; continúa ese archivo sin sobrescribirlo.')
    if code_style is None:code_style=default_code_style(course)
    if code_style not in ('mn-gray','clean-image'):raise ValueError('Estilo de código inválido.')
    if template and not is_template(Path(template)):raise ValueError('El formato debe ser un DOCX estudiante compatible de cuatro tablas.')
    if capture_profile:capture_options(capture_profile)
    path=init_lab(destination,guide,language,name)
    report=load(path);report['meta']['curso']=course
    if template:
        if not is_template(Path(template)):raise ValueError('El formato debe ser un DOCX estudiante compatible de cuatro tablas.')
        target=destination/'documentos/formato_estudiante.docx';shutil.copy2(template,target)
        report['workflow']['template']=str(target.relative_to(destination))
    if capture_profile:
        capture_options(capture_profile)
        target=destination/'assets/capture.toml';target.parent.mkdir(exist_ok=True);shutil.copy2(capture_profile,target)
        report['workflow']['capture_profile']=str(target.relative_to(destination))
    report['workflow']['code_style']=code_style
    report['workflow']['output_dir']='entrega'
    report['workflow']['image_border']=True
    report['workflow']['brief']={'course_directory':str(destination.parent),'lab_directory':str(destination)}
    report['workflow']['brief'].update({'style':'lab07-estudiante','detail':detail,'code_style':code_style,
        'template':'propia' if template else 'incluida','capture':'Alacritty + fish + Starship reales',
        'decisions_source':'respuestas del iniciador de laboratorio','pending_questions':['datos de presentación pendientes']})
    save(path,report)
    save(destination/'assets_disponibles.json',asset_inventory(path))
    prompt=f'''# Tarea para el asistente

Trabaja el laboratorio «{name}» de {course} en {language}.
Lee primero {ROOT}/skills/informes-laboratorio-generico/SKILL.md y sus referencias según la fase.
Usa el motor {ROOT}/scripts/labforge.py; ejecuta --help para ver sus comandos.

El proyecto está preparado en {destination}.
La guía está en {destination / report['workflow']['guide']}.
El contenido y las preferencias están en {path}.
El inventario está en {destination}/assets_disponibles.json.
Crea toda estructura de código dentro de {destination}/src. Las evidencias van en {destination}/evidencias y los informes en {destination}/entrega. No generes la entrega en la carpeta de herramientas ni en el directorio desde el que se lanzó el comando.

Preferencias ya respondidas: estilo estudiante de Lab07, detalle {detail}, código {code_style}, capturas reales Alacritty/fish/Starship.
MN usa código editable con fondo gris sin marco; otros cursos usan imágenes limpias del código, que nunca sustituyen las capturas de ejecución.
Aplica el perfil visual central: capturas recortadas al contenido, misma escala de letra entre capturas y bordes grises simples en las imágenes.
Pregunta solamente por datos o decisiones que falten; comienza por leer la guía y registrar toda su cobertura.
Resuelve, ejecuta, comprueba y redacta buen contenido a partir de evidencia actual. Genera DOCX y PDF y revisa las páginas.
Si una capacidad falta, conserva resultados válidos y entrega un borrador explícito con pendientes. No inventes capturas ni afirmes haber ejecutado comandos sin sus registros.
'''
    (destination/'PROMPT_PARA_LLM.md').write_text(prompt,encoding='utf-8')
    return path


def choose(label, choices, default=0):
    print('\n'+label)
    for i,(title,_) in enumerate(choices,1):print(f'  {i}. {title}')
    while True:
        answer=input(f'Opción [{default+1}]: ').strip()
        try:
            index=int(answer)-1 if answer else default
            if 0<=index<len(choices):return choices[index][1]
        except ValueError:pass
        print('Elige uno de los números mostrados.')


def main(folder=None):
    folder=Path(folder or ROOT).resolve()
    print('SisLabForge · preparar laboratorio\n')
    name=input('¿Qué laboratorio vas a trabajar? (ej. MN Lab07): ').strip()
    if not name:raise ValueError('Escribe el laboratorio que deseas preparar.')
    found=discover(folder)
    if not found['guides']:raise ValueError(f'Coloca la guía PDF o DOCX en {folder} o en entradas/ y vuelve a iniciar.')
    guide=choose('¿Qué guía utilizamos?',[(str(p.relative_to(folder)),p) for p in found['guides']])
    course=input('Asignatura / curso: ').strip()
    if not course:raise ValueError('La asignatura es necesaria para elegir cómo mostrar el código.')
    directory=input(f'Carpeta del curso [{course_key(course)}]: ').strip() or course_key(course)
    print('Destino:',project_destination(folder,name,course,directory))
    language=input('Lenguaje requerido (Octave, Python, C++, etc.): ').strip() or 'generic'
    template=choose('¿Qué formato estudiante aplicamos?', [('Plantilla SisLabForge incluida',None)]+[(str(p.relative_to(folder)),p) for p in found['templates']])
    recommended=default_code_style(course)
    styles=[('MN: código editable gris, sin marco','mn-gray'),('Otros cursos: imágenes de código limpias tipo Carbon','clean-image')]
    code_style=choose('¿Cómo mostramos el código?',styles,0 if recommended=='mn-gray' else 1)
    detail=choose('¿Qué desarrollo deseas?', [('Completo, como Lab07','completo'),('Más breve, conservando toda la rúbrica','conciso')])
    profile=choose('¿Qué perfil de captura usamos?', [('Alacritty/fish/Starship reales, fondo opaco y letra legible',None),('Un perfil TOML propio','custom')])
    if profile=='custom':profile=Path(input('Ruta del perfil TOML: ').strip()).expanduser().resolve()
    path=prepare(folder,name,guide,course,language,template,code_style,detail,profile,course_folder=directory)
    print(f'\nLaboratorio preparado: {path}\n')
    print(f'Abre {path.parent}/PROMPT_PARA_LLM.md con el asistente que prefieras.')
    print('El iniciador prepara documentos y preferencias; la resolución la realiza ese asistente siguiendo la skill.')
    return path

if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as error:print('No se pudo preparar:',error);raise SystemExit(1)
