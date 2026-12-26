from django.db.models import Count, Q

from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination

from accounts.permissions import IsScholarSpotAdmin

from .models import DeadlineReminder
from .admin_serializers import AdminReminderSerializer
from .services import REMINDER_DAYS


class AdminReminderPagination(PageNumberPagination):

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminReminderListView(generics.ListAPIView):

    permission_classes = [IsScholarSpotAdmin]

    serializer_class = AdminReminderSerializer

    pagination_class = AdminReminderPagination

    VALID_STATUSES = [

        'pending',
        'sent',
        'failed',
        'cancelled',
        'expired'

    ]

    def get_queryset(self):

        queryset = DeadlineReminder.objects.select_related(

            'student__user',
            'scholarship'

        ).order_by(

            '-created_at',
            '-pk'

        )

        reminder_status = self.request.query_params.get(
            'status', 'all'
        ).strip().lower()

        search = self.request.query_params.get(
            'search', ''
        ).strip()

        if reminder_status != 'all':

            if reminder_status not in self.VALID_STATUSES:

                raise ValidationError({
                    'status': (
                        'Use Pending, Sent, Failed, '
                        'Cancelled, Expired or All.'
                    )
                })

            queryset = queryset.filter(
                status__iexact=reminder_status
            )

        if search:

            queryset = queryset.filter(

                Q(student__user__name__icontains=search)
                | Q(scholarship__scholarship_name__icontains=search)

            )

        return queryset

    def get_statistics(self):

        records = DeadlineReminder.objects.order_by().values(
            'status'
        ).annotate(
            total=Count('pk')
        )

        counts = {
            record['status']: record['total']
            for record in records
        }

        return {

            'total': sum(counts.values()),

            'pending': counts.get('Pending', 0),

            'sent': counts.get('Sent', 0),

            'failed': counts.get('Failed', 0),

            'cancelled': counts.get('Cancelled', 0),

            'expired': counts.get('Expired', 0)

        }

    def list(self, request, *args, **kwargs):

        response = super().list(
            request,
            *args,
            **kwargs
        )

        response.data['stats'] = self.get_statistics()

        response.data['schedule'] = {

            'days_before': list(REMINDER_DAYS),

            'delivery_method': 'Email',

            'dashboard_available': True,

            'editable': False

        }

        response['Cache-Control'] = 'no-store'

        return response