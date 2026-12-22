import csv

from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone

from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from .admin_student_views import IsScholarSpotAdmin

from .report_services import (
    REPORT_TITLES,
    generate_report
)

from .report_pdf import generate_report_pdf


def get_report(report_type):

    if report_type not in REPORT_TITLES:

        raise NotFound('Report type not found.')

    return generate_report(report_type)


def safe_csv_text(value):

    value = str(value)

    if (
        value.lstrip().startswith(('=', '+', '-', '@'))
        or value.startswith(('\t', '\r', '\n'))
    ):

        return "'" + value

    return value


class AdminReportListView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def get(self, request):

        reports = []

        for report_type, title in REPORT_TITLES.items():

            reports.append({
                'report_type': report_type,
                'title': title,

                'view_url': reverse(
                    'admin-report-detail',
                    args=[report_type]
                ),

                'download_url': reverse(
                    'admin-report-download',
                    args=[report_type]
                ),

                'pdf_url': reverse(
                    'admin-report-pdf',
                    args=[report_type]
                )
            })

        return Response(
            {'reports': reports},
            headers={'Cache-Control': 'no-store'}
        )


class AdminReportDetailView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def get(self, request, report_type):

        report = get_report(report_type)

        return Response(
            report,
            headers={'Cache-Control': 'no-store'}
        )


class AdminReportDownloadView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def get(self, request, report_type):

        report = get_report(report_type)

        today = timezone.localdate()

        filename = (
            f'scholarspot_{report_type}_report_{today}.csv'
        )

        response = HttpResponse(
            content_type='text/csv; charset=utf-8'
        )

        response['Content-Disposition'] = (
            f'attachment; filename="{filename}"'
        )

        response['Cache-Control'] = 'no-store'

        response.write('\ufeff')

        writer = csv.writer(response)

        writer.writerow([
            'Section',
            'Metric',
            'Count'
        ])

        for row in report['rows']:

            writer.writerow([
                safe_csv_text(row['section']),
                safe_csv_text(row['metric']),
                row['count']
            ])

        return response


class AdminReportPDFView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def get(self, request, report_type):

        report = get_report(report_type)

        pdf_data = generate_report_pdf(report)

        today = timezone.localdate()

        filename = (
            f'scholarspot_{report_type}_report_{today}.pdf'
        )

        response = HttpResponse(
            pdf_data,
            content_type='application/pdf'
        )

        response['Content-Disposition'] = (
            f'attachment; filename="{filename}"'
        )

        response['Cache-Control'] = 'no-store'

        return response