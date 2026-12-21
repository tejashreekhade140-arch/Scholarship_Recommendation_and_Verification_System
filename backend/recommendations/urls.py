from django.urls import path

from .views import RecommendationView

from .saved_views import (
    SavedScholarshipListView,
    SavedScholarshipDetailView
)


urlpatterns = [
    path(
        '',
        RecommendationView.as_view(),
        name='student-recommendations'
    ),

    path(
        'saved/',
        SavedScholarshipListView.as_view(),
        name='saved-scholarship-list'
    ),

    path(
        'saved/<int:scholarship_id>/',
        SavedScholarshipDetailView.as_view(),
        name='saved-scholarship-detail'
    ),
]