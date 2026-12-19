from django.urls import path

from .views import EligibilityCheckView


urlpatterns = [
    path(
        '<int:scholarship_id>/',
        EligibilityCheckView.as_view(),
        name='eligibility-check'
    ),
]