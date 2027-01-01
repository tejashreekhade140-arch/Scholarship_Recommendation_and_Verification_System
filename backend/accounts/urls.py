from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    CurrentUserView,
    StudentProfileView,
    ForgotPasswordView,
    VerifyOTPView,
    ResetPasswordView
)

from .password_change_views import ChangePasswordView


urlpatterns = [

    # Authentication APIs
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('login/', LoginView.as_view(), name='auth-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='auth-token-refresh'),
    path('me/', CurrentUserView.as_view(), name='auth-me'),

    # Student Profile API
    path(
        'student-profile/',
        StudentProfileView.as_view(),
        name='student-profile'
    ),

    # Password Reset APIs
    path('forgot-password/', ForgotPasswordView.as_view(), name='forgot-password'),
    path('verify-otp/', VerifyOTPView.as_view(), name='verify-otp'),
    path('reset-password/', ResetPasswordView.as_view(), name='reset-password'),

    # Change Password API
    path(
        'change-password/',
        ChangePasswordView.as_view(),
        name='auth-change-password'
    ),
]