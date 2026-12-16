from django.contrib import admin
from .models import Recommendation, EligibilityAnalysis


@admin.register(Recommendation)
class RecommendationAdmin(admin.ModelAdmin):
    list_display = ('recommend_id', 'student', 'scholarship', 'match_score', 'ranking', 'recommend_status', 'recommended_at')
    list_filter = ('recommend_status',)
    search_fields = ('student__user__name', 'scholarship__scholarship_name')


@admin.register(EligibilityAnalysis)
class EligibilityAnalysisAdmin(admin.ModelAdmin):
    list_display = ('check_id', 'student', 'scholarship', 'criteria', 'result_status', 'overall_status', 'created_at')
    list_filter = ('result_status', 'overall_status')
    search_fields = ('student__user__name', 'scholarship__scholarship_name')