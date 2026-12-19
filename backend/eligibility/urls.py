from django.urls import path

from .views import EligibilityCheckView
from .analysis_views import EligibilityAnalysisView


urlpatterns = [
    path(
        '<int:scholarship_id>/',
        EligibilityCheckView.as_view(),
        name='eligibility-check'
    ),

    path(
        '<int:scholarship_id>/analysis/',
        EligibilityAnalysisView.as_view(),
        name='eligibility-analysis'
    ),
]