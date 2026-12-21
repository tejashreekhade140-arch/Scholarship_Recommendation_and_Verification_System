from django.urls import path

from .reminder_views import DeadlineReminderListView


urlpatterns = [
    path(
        '',
        DeadlineReminderListView.as_view(),
        name='student-reminders'
    ),
]