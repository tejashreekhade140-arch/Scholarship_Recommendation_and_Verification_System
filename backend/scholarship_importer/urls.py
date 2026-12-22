from django.urls import path

from .views import (
    PendingScholarshipListView,
    PendingScholarshipDetailView,
    ApprovePendingScholarshipView,
    RejectPendingScholarshipView
)


urlpatterns = [

    path(
        '',
        PendingScholarshipListView.as_view(),
        name='admin-import-list'
    ),

    path(
        '<int:pending_id>/',
        PendingScholarshipDetailView.as_view(),
        name='admin-import-detail'
    ),

    path(
        '<int:pending_id>/approve/',
        ApprovePendingScholarshipView.as_view(),
        name='admin-import-approve'
    ),

    path(
        '<int:pending_id>/reject/',
        RejectPendingScholarshipView.as_view(),
        name='admin-import-reject'
    ),

]