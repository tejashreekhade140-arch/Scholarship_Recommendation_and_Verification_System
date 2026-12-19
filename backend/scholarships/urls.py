from django.urls import path
from .views import (
    ScholarshipListView,
    ScholarshipDetailView,
    ScholarshipCreateView,
    ScholarshipUpdateView,
    ScholarshipDeleteView,
    ScholarshipVerificationView
)

urlpatterns = [
    path('', ScholarshipListView.as_view(), name='scholarship-list'),
    path('create/', ScholarshipCreateView.as_view(), name='scholarship-create'),
    path('<int:scholarship_id>/update/', ScholarshipUpdateView.as_view(), name='scholarship-update'),
    path('<int:scholarship_id>/delete/', ScholarshipDeleteView.as_view(), name='scholarship-delete'),
    path('<int:scholarship_id>/verification/', ScholarshipVerificationView.as_view(), name='scholarship-verification'),
    path('<int:scholarship_id>/', ScholarshipDetailView.as_view(), name='scholarship-detail'),
]