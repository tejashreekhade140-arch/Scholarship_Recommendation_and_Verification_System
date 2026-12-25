from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAdminUser, SAFE_METHODS

from .models import Scholarship, RequiredDocument
from .document_serializers import RequiredDocumentSerializer
from .visibility import get_visible_scholarships

class DocumentListCreateView(generics.ListCreateAPIView):

    serializer_class = RequiredDocumentSerializer

    def get_permissions(self):

        if self.request.method in SAFE_METHODS:
            return [AllowAny()]

        return [IsAdminUser()]

    def get_scholarship(self):

        return get_object_or_404(
            get_visible_scholarships(self.request.user),
            scholarship_id=self.kwargs['scholarship_id']
        )

    def get_queryset(self):

        return RequiredDocument.objects.filter(
            scholarship=self.get_scholarship()
        ).order_by('-is_mandatory', 'document_name')

    def perform_create(self, serializer):

        serializer.save(
            scholarship=self.get_scholarship()
        )


class DocumentDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = RequiredDocumentSerializer
    lookup_field = 'required_doc_id'

    def get_permissions(self):

        if self.request.method in SAFE_METHODS:
            return [AllowAny()]

        return [IsAdminUser()]

    def get_queryset(self):

        scholarship = get_object_or_404(
            get_visible_scholarships(self.request.user),
            scholarship_id=self.kwargs['scholarship_id']
        )

        return RequiredDocument.objects.filter(
            scholarship=scholarship
        )