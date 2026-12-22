from django.urls import path

from .dashboard_views import StudentDashboardView
from .admin_dashboard_views import AdminDashboardView


urlpatterns = [

    path(
        'student/',
        StudentDashboardView.as_view(),
        name='student-dashboard'
    ),

    path(
        'admin/',
        AdminDashboardView.as_view(),
        name='admin-dashboard'
    ),
]