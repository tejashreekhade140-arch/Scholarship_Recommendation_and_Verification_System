from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.admin_student_views import IsScholarSpotAdmin

from .models import PendingScholarship

from .serializers import (
    PendingScholarshipListSerializer,
    PendingScholarshipDetailSerializer,
    PendingScholarshipUpdateSerializer
)

from .services import (
    approve_pending_scholarship,
    reject_pending_scholarship
)


class ImportPagination(PageNumberPagination):

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class PendingScholarshipListView(generics.ListAPIView):

    permission_classes = [IsScholarSpotAdmin]

    serializer_class = PendingScholarshipListSerializer

    pagination_class = ImportPagination

    def get_queryset(self):

        queryset = PendingScholarship.objects.all().order_by(
            '-collected_at', '-pending_id'
        )

        review_status = self.request.query_params.get(
            'status', 'Pending'
        ).strip().lower()

        search = self.request.query_params.get(
            'search', ''
        ).strip()

        if review_status in ['pending', 'approved', 'rejected']:

            queryset = queryset.filter(
                review_status__iexact=review_status
            )

        elif review_status != 'all':

            raise ValidationError({
                'status': 'Use Pending, Approved, Rejected or all.'
            })

        if search:

            queryset = queryset.filter(
                Q(scholarship_name__icontains=search)
                | Q(provider_name__icontains=search)
                | Q(source_name__icontains=search)
            )

        return queryset


class PendingScholarshipDetailView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def get(self, request, pending_id):

        pending = get_object_or_404(
            PendingScholarship,
            pending_id=pending_id
        )

        return Response(
            PendingScholarshipDetailSerializer(pending).data
        )

    @transaction.atomic
    def patch(self, request, pending_id):

        pending = get_object_or_404(
            PendingScholarship.objects.select_for_update(),
            pending_id=pending_id
        )

        if pending.review_status != PendingScholarship.ReviewStatus.PENDING:

            return Response(
                {
                    'error': 'Only pending scholarships can be edited.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = PendingScholarshipUpdateSerializer(
            pending,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)

        pending = serializer.save()

        return Response(
            {
                'message': 'Scholarship details updated successfully.',
                'scholarship': PendingScholarshipDetailSerializer(
                    pending
                ).data
            },
            status=status.HTTP_200_OK
        )


class ApprovePendingScholarshipView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def post(self, request, pending_id):

        try:

            scholarship = approve_pending_scholarship(
                pending_id=pending_id,
                admin_user=request.user
            )

        except PendingScholarship.DoesNotExist:

            raise NotFound(
                'Imported scholarship not found.'
            )

        except DjangoValidationError as error:

            raise ValidationError({
                'detail': error.messages
            })

        return Response(
            {
                'message': 'Scholarship approved successfully.',
                'pending_id': pending_id,
                'scholarship_id': scholarship.pk,
                'scholarship_name': scholarship.scholarship_name,
                'review_status': 'Approved'
            },
            status=status.HTTP_200_OK
        )


class RejectPendingScholarshipView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def post(self, request, pending_id):

        try:

            pending = reject_pending_scholarship(
                pending_id=pending_id,
                admin_user=request.user
            )

        except PendingScholarship.DoesNotExist:

            raise NotFound(
                'Imported scholarship not found.'
            )

        except DjangoValidationError as error:

            raise ValidationError({
                'detail': error.messages
            })

        return Response(
            {
                'message': 'Scholarship rejected successfully.',
                'pending_id': pending.pending_id,
                'review_status': pending.review_status
            },
            status=status.HTTP_200_OK
        )