from django.urls import path

from .admin_student_views import (
    AdminStudentListView,
    AdminStudentDetailView,
    AdminStudentStatusView
)


urlpatterns = [

    path(
        '',
        AdminStudentListView.as_view(),
        name='admin-student-list'
    ),

    path(
        '<int:user_id>/',
        AdminStudentDetailView.as_view(),
        name='admin-student-detail'
    ),

    path(
        '<int:user_id>/status/',
        AdminStudentStatusView.as_view(),
        name='admin-student-status'
    ),

]