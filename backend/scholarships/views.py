
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAdminUser

from .models import Scholarship
from .serializers import ScholarshipSerializer


class ScholarshipListView(generics.ListAPIView):
    """
    Public API to retrieve all scholarships.
    """

    queryset = Scholarship.objects.all().order_by('-created_at')
    serializer_class = ScholarshipSerializer
    permission_classes = [AllowAny]

class ScholarshipDetailView(generics.RetrieveAPIView):
    """
    Public API to retrieve a single scholarship by ID.
    """

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [AllowAny]
    lookup_field = 'scholarship_id'

class ScholarshipCreateView(generics.CreateAPIView):
    """
    Admin-only API to create a new scholarship.
    """

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsAdminUser]

class ScholarshipUpdateView(generics.UpdateAPIView):
    """
    Admin-only API to update an existing scholarship.
    """

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsAdminUser]
    lookup_field = 'scholarship_id'

class ScholarshipDeleteView(generics.DestroyAPIView):
    """
    Admin-only API to delete an existing scholarship.
    """

    queryset = Scholarship.objects.all()
    serializer_class = ScholarshipSerializer
    permission_classes = [IsAdminUser]
    lookup_field = 'scholarship_id'