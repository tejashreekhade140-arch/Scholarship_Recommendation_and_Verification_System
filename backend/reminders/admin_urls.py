from django.urls import path

from .admin_views import AdminReminderListView


urlpatterns = [

    path(
        '',
        AdminReminderListView.as_view(),
        name='admin-notifications'
    ),

]