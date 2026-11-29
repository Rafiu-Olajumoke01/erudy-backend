from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import User
from .serializers import UserSerializer
from rest_framework import status, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.authtoken.models import Token
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from rest_framework.exceptions import ValidationError as APIValidationError

NON_TEACHING_STAFF_ROLES = [User.Role.BURSAR, User.Role.REGISTRAR]


class IsPlatformOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.PLATFORM_OWNER


class IsSchoolAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.SCHOOL_ADMIN


class UserActiveSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'is_active']
        read_only_fields = ['id']


class UpdateSchoolAdminStatusView(generics.UpdateAPIView):
    """Platform Owner activates or deactivates a School Admin account (PATCH is_active only)."""
    serializer_class = UserActiveSerializer
    permission_classes = [IsPlatformOwner]
    http_method_names = ['patch', 'options']

    def get_queryset(self):
        return User.objects.filter(role=User.Role.SCHOOL_ADMIN)


class CreateSchoolAdminView(generics.CreateAPIView):
    """Platform Owner creates a School Admin for a specific school."""
    serializer_class = UserSerializer
    permission_classes = [IsPlatformOwner]

    def perform_create(self, serializer):
        serializer.save(role=User.Role.SCHOOL_ADMIN)


class CreateTutorView(generics.CreateAPIView):
    """School Admin creates a Tutor — automatically tied to their own school."""
    serializer_class = UserSerializer
    permission_classes = [IsSchoolAdmin]

    def perform_create(self, serializer):
        serializer.save(role=User.Role.TUTOR, school=self.request.user.school)


class MeView(APIView):
    """Returns the logged-in user's basic details, so the frontend knows where to send them."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        school = user.school
        return Response({
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": user.role,
            "school": {
                "id": school.id,
                "name": school.name,
                "slug": school.slug,
            } if school else None,
        })


class UserListView(generics.ListAPIView):
    """List users — scoped to the requester's own school (except Platform Owner sees all)."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Role.PLATFORM_OWNER:
            return User.objects.all()
        return User.objects.filter(school=user.school)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        if not old_password or not new_password:
            return Response({'detail': 'old_password and new_password are required.'}, status=status.HTTP_400_BAD_REQUEST)
        if not request.user.check_password(old_password):
            return Response({'detail': 'Old password is incorrect.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(new_password, request.user)
        except ValidationError as e:
            return Response({'detail': list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(new_password)
        request.user.save()
        Token.objects.filter(user=request.user).delete()
        token = Token.objects.create(user=request.user)
        return Response({'token': token.key})

class ForgotPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        email = (request.data.get('email') or '').strip()
        if email:
            for user in User.objects.filter(email__iexact=email, is_active=True):
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
                send_mail(
                    'Reset your password',
                    f'Use this link to reset your password:\n\n{link}\n\nIf you did not request this, ignore this email.',
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                )
        return Response({'detail': 'If that email exists, a reset link has been sent.'})


class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        uid = request.data.get('uid')
        token = request.data.get('token')
        new_password = request.data.get('new_password')
        if not uid or not token or not new_password:
            return Response({'detail': 'uid, token and new_password are required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)))
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None
        if user is None or not default_token_generator.check_token(user, token):
            return Response({'detail': 'Invalid or expired link.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(new_password, user)
        except ValidationError as e:
            return Response({'detail': list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(new_password)
        user.save()
        Token.objects.filter(user=user).delete()
        return Response({'detail': 'Password reset successful.'})

class CreateNonTeachingStaffView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsSchoolAdmin]

    def perform_create(self, serializer):
        role = self.request.data.get('role')
        if role not in NON_TEACHING_STAFF_ROLES:
            raise APIValidationError({'role': 'Must be one of: bursar, registrar.'})
        serializer.save(role=role, school=self.request.user.school)


class CreateParentView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsSchoolAdmin]

    def perform_create(self, serializer):
        serializer.save(role=User.Role.PARENT, school=self.request.user.school)