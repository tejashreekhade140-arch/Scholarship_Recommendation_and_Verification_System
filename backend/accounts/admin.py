from django.contrib import admin
from .models import User, StudentProfile


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('user_id', 'name', 'email', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('name', 'email')
    ordering = ('user_id',)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('student_id', 'user', 'course', 'category', 'domicile_state', 'academic_score', 'family_income')
    list_filter = ('course', 'category', 'domicile_state')
    search_fields = ('user__name', 'user__email', 'course')