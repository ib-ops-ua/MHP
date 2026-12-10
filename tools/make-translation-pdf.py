#!/usr/bin/env python3
"""Render an AI translation (plain text) into a PDF for the library.
  python3 tools/make-translation-pdf.py tools/translations/<name>.<lang>.txt web/law/<name>-<lang>-ai.pdf
Text format: '# Title' (first line), '## Heading', '### Subheading', '> source note', paragraphs separated
by a blank line. Every PDF starts with the owner's required notice (09.12.2026): «Текст перекладено за
допомогою ШІ» (English files: the same in English and Ukrainian) and says the translation is unofficial."""
import sys
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('Serif', F + 'DejaVuSerif.ttf'))
pdfmetrics.registerFont(TTFont('Serif-Bold', F + 'DejaVuSerif-Bold.ttf'))
pdfmetrics.registerFont(TTFont('Serif-Italic', F + 'DejaVuSerif-Italic.ttf'))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily('Serif', normal='Serif', bold='Serif-Bold', italic='Serif-Italic', boldItalic='Serif-Bold')

NOTICE = {
    'uk': ('Текст перекладено за допомогою ШІ',
           'Це неофіційний переклад, виконаний штучним інтелектом для навчального застосунку «МГП». '
           'Юридичну силу має лише текст мовою оригіналу.'),
    'en': ('Text translated with AI · Текст перекладено за допомогою ШІ',
           'This is an unofficial translation made by artificial intelligence for the IHL learning app. '
           'Only the original-language text is authoritative.'),
}

def main(src, dst):
    lang = 'en' if src.endswith('.en.txt') else 'uk'
    body = ParagraphStyle('b', fontName='Serif', fontSize=11, leading=15.5, alignment=TA_JUSTIFY, spaceAfter=6)
    h1 = ParagraphStyle('h1', fontName='Serif-Bold', fontSize=15, leading=19, alignment=TA_CENTER, spaceAfter=10, spaceBefore=4)
    h2 = ParagraphStyle('h2', fontName='Serif-Bold', fontSize=12.5, leading=16, spaceBefore=10, spaceAfter=6)
    h3 = ParagraphStyle('h3', fontName='Serif-Bold', fontSize=11, leading=15, spaceBefore=6, spaceAfter=4)
    note = ParagraphStyle('n', fontName='Serif-Italic', fontSize=9.5, leading=13, textColor=colors.HexColor('#444444'), spaceAfter=8)
    nh = ParagraphStyle('nh', fontName='Serif-Bold', fontSize=12, leading=15, alignment=TA_CENTER)
    nb = ParagraphStyle('nb', fontName='Serif', fontSize=9.5, leading=13, alignment=TA_CENTER)
    t, d = NOTICE[lang]
    box = Table([[Paragraph(escape(t), nh)], [Paragraph(escape(d), nb)]], colWidths=[170 * mm])
    box.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 1.2, colors.HexColor('#8a6d1f')),
                             ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fff6dc')),
                             ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
    story = [box, Spacer(1, 8 * mm)]
    title = ''
    for block in open(src, encoding='utf-8').read().strip().split('\n\n'):
        b = ' '.join(x.strip() for x in block.strip().split('\n'))
        if not b:
            continue
        if b.startswith('# '):
            title = b[2:]; story.append(Paragraph(escape(b[2:]), h1))
        elif b.startswith('## '):
            story.append(Paragraph(escape(b[3:]), h2))
        elif b.startswith('### '):
            story.append(Paragraph(escape(b[4:]), h3))
        elif b.startswith('> '):
            story.append(Paragraph(escape(b[2:]), note))
        else:
            story.append(Paragraph(escape(b), body))
    def footer(c, doc):
        c.saveState(); c.setFont('Serif', 8); c.setFillColor(colors.HexColor('#666666'))
        c.drawString(20 * mm, 10 * mm, t.split(' · ')[0])
        c.drawRightString(190 * mm, 10 * mm, str(doc.page)); c.restoreState()
    doc = SimpleDocTemplate(dst, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                            title=title + (' — переклад ШІ' if lang == 'uk' else ' — AI translation'), author='WOW IHL app (AI translation)')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(dst)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
