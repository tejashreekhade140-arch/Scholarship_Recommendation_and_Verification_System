from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


def draw_footer(canvas, doc):

    canvas.saveState()

    width, height = A4

    canvas.setStrokeColor(
        colors.HexColor('#CBD5E1')
    )

    canvas.line(
        doc.leftMargin,
        48,
        width - doc.rightMargin,
        48
    )

    canvas.setFont('Helvetica', 9)

    canvas.setFillColor(
        colors.HexColor('#64748B')
    )

    canvas.drawString(
        doc.leftMargin,
        33,
        'ScholarSpot | System-generated report'
    )

    canvas.drawRightString(
        width - doc.rightMargin,
        33,
        f'Page {canvas.getPageNumber()}'
    )

    canvas.restoreState()


def generate_report_pdf(report):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=42,
        leftMargin=42,
        topMargin=42,
        bottomMargin=65,
        title=report['report_title'],
        author='ScholarSpot Administration'
    )

    styles = getSampleStyleSheet()

    brand_style = ParagraphStyle(
        'ScholarSpotBrand',
        parent=styles['Title'],
        fontName='Helvetica-Bold',
        fontSize=26,
        leading=31,
        textColor=colors.HexColor('#1D4ED8'),
        alignment=TA_CENTER
    )

    subtitle_style = ParagraphStyle(
        'ScholarSpotSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#475569')
    )

    report_style = ParagraphStyle(
        'ScholarSpotReportTitle',
        parent=styles['Heading1'],
        fontSize=18,
        leading=23,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#0F172A')
    )

    cell_style = ParagraphStyle(
        'ScholarSpotCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14
    )

    generated_at = timezone.localtime(
        report['generated_at']
    ).strftime('%d %B %Y, %I:%M %p %Z')

    elements = []

    elements.append(
        Paragraph('ScholarSpot', brand_style)
    )

    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            'Scholarship Recommendation and Verification System',
            subtitle_style
        )
    )

    elements.append(Spacer(1, 24))

    elements.append(
        Paragraph(
            escape(report['report_title']),
            report_style
        )
    )

    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            f'Generated on: {escape(generated_at)}',
            subtitle_style
        )
    )

    elements.append(Spacer(1, 24))

    table_data = [
        ['Section', 'Description', 'Count']
    ]

    for row in report['rows']:

        table_data.append([
            Paragraph(
                escape(str(row['section'])),
                cell_style
            ),
            Paragraph(
                escape(str(row['metric'])),
                cell_style
            ),
            str(row['count'])
        ])

    table = Table(
        table_data,
        colWidths=[
            document.width * 0.25,
            document.width * 0.63,
            document.width * 0.12
        ],
        repeatRows=1
    )

    table.setStyle(TableStyle([

        ('BACKGROUND', (0, 0), (-1, 0),
         colors.HexColor('#1E3A8A')),

        ('TEXTCOLOR', (0, 0), (-1, 0),
         colors.white),

        ('FONTNAME', (0, 0), (-1, 0),
         'Helvetica-Bold'),

        ('FONTSIZE', (0, 0), (-1, -1), 10),

        ('ALIGN', (2, 0), (2, -1), 'RIGHT'),

        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),

        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor('#F1F5F9')
        ]),

        ('GRID', (0, 0), (-1, -1), 0.5,
         colors.HexColor('#CBD5E1')),

        ('TOPPADDING', (0, 0), (-1, -1), 10),

        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),

        ('LEFTPADDING', (0, 0), (-1, -1), 10),

        ('RIGHTPADDING', (0, 0), (-1, -1), 10),

    ]))

    elements.append(table)

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            'This report contains system-generated statistics '
            'based on the records available at the time of generation.',
            styles['Normal']
        )
    )

    document.build(
        elements,
        onFirstPage=draw_footer,
        onLaterPages=draw_footer
    )

    pdf_data = buffer.getvalue()

    buffer.close()

    return pdf_data