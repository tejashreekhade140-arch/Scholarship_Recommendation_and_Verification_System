from django.contrib import admin
from .models import Scholarship, ScholarshipVerification, EligibilityCriteria, RequiredDocument


@admin.register(Scholarship)
class ScholarshipAdmin(admin.ModelAdmin):
    list_display = ('scholarship_id', 'scholarship_name', 'provider_name', 'applicable_category', 'amount', 'deadline', 'scholarship_status')
    list_filter = ('scholarship_status', 'applicable_category')
    search_fields = ('scholarship_name', 'provider_name', 'eligible_course')


@admin.register(ScholarshipVerification)
class ScholarshipVerificationAdmin(admin.ModelAdmin):
    list_display = ('verification_id', 'scholarship', 'user', 'verification_status', 'verified_at')
    list_filter = ('verification_status',)
    search_fields = ('scholarship__scholarship_name', 'user__email')


@admin.register(EligibilityCriteria)
class EligibilityCriteriaAdmin(admin.ModelAdmin):
    list_display = ('criteria_id', 'scholarship', 'criteria_name', 'criteria_type', 'comparison_operator', 'is_mandatory')
    list_filter = ('criteria_type', 'is_mandatory')
    search_fields = ('scholarship__scholarship_name', 'criteria_name')


@admin.register(RequiredDocument)
class RequiredDocumentAdmin(admin.ModelAdmin):
    list_display = ('required_doc_id', 'scholarship', 'document_name', 'is_mandatory')
    list_filter = ('is_mandatory',)
    search_fields = ('scholarship__scholarship_name', 'document_name')