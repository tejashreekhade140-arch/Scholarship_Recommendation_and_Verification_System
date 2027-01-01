from django.contrib import admin
from django.http import JsonResponse
from django.urls import path, include


def api_root(request):
    return JsonResponse({
        'project': 'ScholarSpot API',
        'status': 'running',
        'endpoints': {
            'admin': '/admin/',
            'auth': '/api/auth/',
            'scholarships': '/api/scholarships/',
            'eligibility': '/api/eligibility/<scholarship_id>/',
            'recommendations': '/api/recommendations/',
        }
    })


urlpatterns = [
    path('', api_root, name='api-root'),
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/scholarships/', include('scholarships.urls')),
    path('api/eligibility/', include('eligibility.urls')),
    path('api/recommendations/', include('recommendations.urls')),
    path('api/reminders/', include('reminders.urls')),
    path('api/dashboard/', include('accounts.dashboard_urls')),
    path('api/admin/students/',include('accounts.admin_student_urls')),
    path('api/admin/imports/',include('scholarship_importer.urls')),
    path('api/admin/reports/',include('accounts.report_urls')),
    path('api/admin/notifications/', include('reminders.admin_urls')),
]