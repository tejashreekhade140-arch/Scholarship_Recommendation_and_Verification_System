from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import PendingScholarship

from .services import (
    approve_pending_scholarship,
    reject_pending_scholarship
)


@admin.register(PendingScholarship)
class PendingScholarshipAdmin(admin.ModelAdmin):

    list_display = (
        'scholarship_name',
        'provider_name',
        'source_name',
        'review_status',
    )

    list_filter = (
        'review_status',
        'source_name',
    )

    search_fields = (
        'scholarship_name',
        'provider_name',
        'source_name',
    )

    readonly_fields = (
        'source_name',
        'source_url',
        'scholarship_name',
        'provider_name',
        'raw_data',
        'collected_at',
        'review_status',
        'reviewed_by',
        'reviewed_at',
        'approved_scholarship',
    )

    actions = [
        'approve_selected_scholarships',
        'reject_selected_scholarships',
    ]

    fieldsets = (
        ('Source Information', {
            'fields': (
                'source_name',
                'source_url',
                'collected_at',
            )
        }),

        ('Collected Scholarship Information', {
            'fields': (
                'scholarship_name',
                'provider_name',
                'deadline',
                'raw_data',
            )
        }),

        ('Admin Review', {
            'fields': (
                'description',
                'applicable_category',
                'scholarship_status',
                'amount',
                'official_app_url',
                'academic_requirement',
                'income_limit',
                'eligible_course',
                'review_status',
                'reviewed_by',
                'approved_scholarship',
                'reviewed_at',
            )
        }),
    )

    ordering = ('-collected_at',)

    def get_readonly_fields(self, request, obj=None):

        if (
            obj
            and obj.review_status
            != PendingScholarship.ReviewStatus.PENDING
        ):

            return tuple(
                field.name
                for field in self.model._meta.fields
                if not field.primary_key
            )

        return super().get_readonly_fields(request, obj)

    @admin.action(description="Approve selected scholarships")
    def approve_selected_scholarships(self, request, queryset):

        approved_count = 0
        error_count = 0

        for pending in queryset:

            try:

                approve_pending_scholarship(
                    pending.pending_id,
                    request.user
                )

                approved_count += 1

            except (
                ValidationError,
                PendingScholarship.DoesNotExist
            ) as error:

                error_count += 1

                self.message_user(
                    request,
                    f"{pending.scholarship_name}: {error}",
                    level=messages.ERROR
                )

        if approved_count:

            self.message_user(
                request,
                f"{approved_count} scholarship(s) approved successfully.",
                level=messages.SUCCESS
            )

        if error_count:

            self.message_user(
                request,
                f"{error_count} scholarship(s) could not be approved.",
                level=messages.WARNING
            )

    @admin.action(description="Reject selected scholarships")
    def reject_selected_scholarships(self, request, queryset):

        rejected_count = 0
        error_count = 0

        for pending in queryset:

            try:

                reject_pending_scholarship(
                    pending.pending_id,
                    request.user
                )

                rejected_count += 1

            except (
                ValidationError,
                PendingScholarship.DoesNotExist
            ) as error:

                error_count += 1

                self.message_user(
                    request,
                    f"{pending.scholarship_name}: {error}",
                    level=messages.ERROR
                )

        if rejected_count:

            self.message_user(
                request,
                f"{rejected_count} scholarship(s) rejected successfully.",
                level=messages.SUCCESS
            )

        if error_count:

            self.message_user(
                request,
                f"{error_count} scholarship(s) could not be rejected.",
                level=messages.WARNING
            )