from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from .views import (
    CreateSchoolAdminView,
    UpdateSchoolAdminStatusView,
    CreateTutorView,
    CreateNonTeachingStaffView,
    CreateParentView,
    UserListView,
    MeView,
    LogoutView,
    ChangePasswordView,
    ForgotPasswordView,
    ResetPasswordView,
)

urlpatterns = [
    path('login/', obtain_auth_token, name='api-login'),
    path('me/', MeView.as_view(), name='api-me'),
    path('users/create-school-admin/', CreateSchoolAdminView.as_view(), name='create-school-admin'),
    path('users/create-tutor/', CreateTutorView.as_view(), name='create-tutor'),
    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:pk>/', UpdateSchoolAdminStatusView.as_view(), name='update-school-admin-status'),
    path('logout/', LogoutView.as_view(), name='api-logout'),
    path('change-password/', ChangePasswordView.as_view(), name='api-change-password'),
    path('forgot-password/', ForgotPasswordView.as_view(), name='api-forgot-password'),
    path('reset-password/', ResetPasswordView.as_view(), name='api-reset-password'),
    path('users/create-staff/', CreateNonTeachingStaffView.as_view(), name='create-staff'),
    path('users/create-parent/', CreateParentView.as_view(), name='create-parent'),
]