from django.urls import path

from .views import (
    ScholarshipListView,
    ScholarshipDetailView,
    ScholarshipCreateView,
    ScholarshipUpdateView,
    ScholarshipDeleteView,
    ScholarshipVerificationView
)

from .criteria_views import (
    CriteriaListCreateView,
    CriteriaDetailView
)

urlpatterns = [
    path('', ScholarshipListView.as_view(), name='scholarship-list'),
    path('create/', ScholarshipCreateView.as_view(), name='scholarship-create'),
    path('<int:scholarship_id>/update/', ScholarshipUpdateView.as_view(), name='scholarship-update'),
    path('<int:scholarship_id>/delete/', ScholarshipDeleteView.as_view(), name='scholarship-delete'),
    path('<int:scholarship_id>/verification/', ScholarshipVerificationView.as_view(), name='scholarship-verification'),

    # Eligibility Criteria
    path('<int:scholarship_id>/criteria/', CriteriaListCreateView.as_view(), name='criteria-list-create'),
    path('<int:scholarship_id>/criteria/<int:criteria_id>/', CriteriaDetailView.as_view(), name='criteria-detail'),
    path('<int:scholarship_id>/', ScholarshipDetailView.as_view(), name='scholarship-detail'),
]