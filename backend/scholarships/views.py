from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics
from rest_framework.permissions import AllowAny

from accounts.permissions import IsScholarSpotAdmin

from .models import Scholarship, ScholarshipVerification

from .serializers import (
    ScholarshipSerializer,
    ScholarshipVerificationSerializer
)

from .visibility import get_visible_scholarships


class ScholarshipListView(generics.ListAPIView):

    serializer_class = ScholarshipSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):

        return get_visible_scholarships(
            self.request.user
        ).prefetch_related(
            'verifications'
        ).order_by('-created_at')


class ScholarshipDetailView(generics.RetrieveAPIView):

    serializer_class = ScholarshipSerializer
    permission_classes = [AllowAny]
    lookup_field = 'scholarship_id'

    def get_queryset(self):

        return get_visible_scholarships(
            self.request.user
        ).prefetch_related('verifications')


class ScholarshipCreateView(generics.CreateAPIView):

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsScholarSpotAdmin]


class ScholarshipUpdateView(generics.UpdateAPIView):

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsScholarSpotAdmin]
    lookup_field = 'scholarship_id'


class ScholarshipDeleteView(generics.DestroyAPIView):

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsScholarSpotAdmin]
    lookup_field = 'scholarship_id'


class ScholarshipVerificationView(generics.ListCreateAPIView):

    serializer_class = ScholarshipVerificationSerializer
    permission_classes = [IsScholarSpotAdmin]

    def get_scholarship(self):

        return get_object_or_404(
            Scholarship,
            scholarship_id=self.kwargs['scholarship_id']
        )

    def get_queryset(self):

        return ScholarshipVerification.objects.filter(
            scholarship=self.get_scholarship()
        ).order_by('-created_at', '-pk')

    def perform_create(self, serializer):

        status = serializer.validated_data[
            'verification_status'
        ]

        serializer.save(
            scholarship=self.get_scholarship(),
            user=self.request.user,
            verified_at=(
                timezone.now()
                if status == 'Verified'
                else None
            )
        )