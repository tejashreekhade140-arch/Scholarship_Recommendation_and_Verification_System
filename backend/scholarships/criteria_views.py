from django.shortcuts import get_object_or_404

from rest_framework import generics
from rest_framework.permissions import AllowAny, SAFE_METHODS

from accounts.permissions import IsScholarSpotAdmin

from .models import EligibilityCriteria
from .criteria_serializers import EligibilityCriteriaSerializer
from .visibility import get_visible_scholarships


class CriteriaListCreateView(generics.ListCreateAPIView):

    serializer_class = EligibilityCriteriaSerializer

    def get_permissions(self):

        if self.request.method in SAFE_METHODS:

            return [AllowAny()]

        return [IsScholarSpotAdmin()]

    def get_scholarship(self):

        return get_object_or_404(
            get_visible_scholarships(self.request.user),
            scholarship_id=self.kwargs['scholarship_id']
        )

    def get_queryset(self):

        return EligibilityCriteria.objects.filter(
            scholarship=self.get_scholarship()
        ).order_by('criteria_id')

    def perform_create(self, serializer):

        serializer.save(
            scholarship=self.get_scholarship()
        )


class CriteriaDetailView(
    generics.RetrieveUpdateDestroyAPIView
):

    serializer_class = EligibilityCriteriaSerializer

    lookup_field = 'criteria_id'

    def get_permissions(self):

        if self.request.method in SAFE_METHODS:

            return [AllowAny()]

        return [IsScholarSpotAdmin()]

    def get_queryset(self):

        scholarship = get_object_or_404(
            get_visible_scholarships(self.request.user),
            scholarship_id=self.kwargs['scholarship_id']
        )

        return EligibilityCriteria.objects.filter(
            scholarship=scholarship
        )