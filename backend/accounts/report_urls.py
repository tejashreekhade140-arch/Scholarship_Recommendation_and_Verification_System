from django.urls import path

from .report_views import (
    AdminReportListView,
    AdminReportDetailView,
    AdminReportDownloadView,
    AdminReportPDFView
)


urlpatterns = [

    path(
        '',
        AdminReportListView.as_view(),
        name='admin-report-list'
    ),

    path(
        '<slug:report_type>/',
        AdminReportDetailView.as_view(),
        name='admin-report-detail'
    ),

    path(
        '<slug:report_type>/csv/',
        AdminReportDownloadView.as_view(),
        name='admin-report-download'
    ),

    path(
        '<slug:report_type>/pdf/',
        AdminReportPDFView.as_view(),
        name='admin-report-pdf'
    ),

]