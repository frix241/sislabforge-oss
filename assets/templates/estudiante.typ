// SisLabForge student-report page template. The report data is supplied by lab.json5.
#set page(paper: "a4", margin: (left: 1.905cm, right: 1.905cm, top: 1cm, bottom: 0.9cm), footer: context [#align(center)[#text(size: 8pt)[#counter(page).display()]]])
#set text(font: "{{REPORT_FONT}}", size: 10pt, lang: "es", fill: rgb("#222222"))
#set par(justify: true, leading: 0.62em, spacing: 0.55em)
#set heading(numbering: none)
#show raw.where(block: true): it => block(fill: rgb("#F4F4F4"), inset: 5pt, width: 100%)[#set text(font: "{{CODE_FONT}}", size: 8pt); #it]
#let report-text(value) = text(value)
#let accent = rgb("#9C4824")
#let accent-light = rgb("#743419")
#let rule = rgb("#BFBFBF")
#let student-title(lab, title) = [
  #align(center)[#text(size: 16pt, weight: "bold")[INFORME DE LABORATORIO]]
  #align(center)[#text(size: 11pt, weight: "bold")[ (formato estudiante) ]]
  #v(8pt)
]
#let student-section(title) = [
  #block(fill: accent, inset: (x: 7pt, y: 4pt), width: 100%)[#text(fill: white, weight: "bold", size: 10.5pt)[#text(title)]]
  #v(4pt)
]
#let student-cover(course, title, lab, period, cycle, date, time, students, teacher, logo) = [
  #align(center)[#image(logo, width: 1.15cm) #h(0.25cm) #text(weight: "bold", fill: accent)[SisLabForge]]
  #v(7pt)
  #student-title(lab, title)
  #table(columns: (1fr, 2fr), stroke: 0.5pt + rule, inset: 5pt,
    [*ASIGNATURA:*], [#text(course)],
    [*TÍTULO DE LA PRÁCTICA:*], [#text(title)],
    [*NÚMERO DE PRÁCTICA:*], [#text(lab)],
    [*AÑO LECTIVO:*], [#text(period)],
    [*NRO. SEMESTRE:*], [#text(cycle)],
    [*FECHA DE PRESENTACIÓN:*], [#text(date)],
    [*HORA DE PRESENTACIÓN:*], [#text(time)],
    [*INTEGRANTE (s):*], [#text(students)],
    [*DOCENTE(s):*], [#text(teacher)],
  )
  #v(8pt)
]
#let student-subsection(title) = [
  #text(size: 10.5pt, weight: "bold", fill: accent-light)[#text(title)]
  #linebreak()
  #v(2pt)
]
#let student-heading(level, title) = [
  #if level <= 1 {
    text(size: 12pt, weight: "bold", fill: accent-light, title)
  } else {
    text(size: 10.5pt, weight: "bold", fill: accent-light, title)
  }
  #linebreak()
]
