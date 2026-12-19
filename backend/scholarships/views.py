from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAdminUser

from .models import Scholarship, ScholarshipVerification
from .serializers import (
    ScholarshipSerializer,
    ScholarshipVerificationSerializer
)


class ScholarshipListView(generics.ListAPIView):
    """Public API to retrieve all scholarships."""

    queryset = Scholarship.objects.prefetch_related(
        'verifications'
    ).order_by('-created_at')

    serializer_class = ScholarshipSerializer
    permission_classes = [AllowAny]


class ScholarshipDetailView(generics.RetrieveAPIView):
    """Public API to retrieve a single scholarship."""

    queryset = Scholarship.objects.prefetch_related('verifications')
    serializer_class = ScholarshipSerializer
    permission_classes = [AllowAny]
    lookup_field = 'scholarship_id'


class ScholarshipCreateView(generics.CreateAPIView):
    """Admin-only API to create a scholarship."""

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsAdminUser]


class ScholarshipUpdateView(generics.UpdateAPIView):
    """Admin-only API to update a scholarship."""

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsAdminUser]
    lookup_field = 'scholarship_id'


class ScholarshipDeleteView(generics.DestroyAPIView):
    """Admin-only API to delete a scholarship."""

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsAdminUser]
    lookup_field = 'scholarship_id'


class ScholarshipVerificationView(generics.ListCreateAPIView):
    """Admin-only API to verify scholarships and view history."""

    serializer_class = ScholarshipVerificationSerializer
    permission_classes = [IsAdminUser]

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
        status = serializer.validated_data['verification_status']

        serializer.save(
            scholarship=self.get_scholarship(),
            user=self.request.user,
            verified_at=timezone.now() if status == 'Verified' else None
        )