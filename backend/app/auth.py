"""
Accounts: sign up, log in, reset a password.

Signing up and resetting both take two requests. The first emails a code and
stores nothing else. The second repeats the details along with the code. So an
account exists only once its email address is proven, and the password set is
always the one sent by whoever has the code.

Responses never say whether an address has an account.
"""

import logging
from smtplib import SMTPException

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone
from knox.models import get_token_model
from rest_framework import serializers
from rest_framework.exceptions import APIException, Throttled
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .models import Batch, EmailCode, School, User, UserManager

logger = logging.getLogger(__name__)


# --- Rate limits ---

class PerIP(SimpleRateThrottle):
    """Generous, since a whole hostel might share one address."""
    scope = 'auth-ip'
    rate = '60/min'

    def get_cache_key(self, request, view):
        return f'throttle-{self.scope}-{self.get_ident(request)}'


class PerLogin(SimpleRateThrottle):
    """Slows down guessing without letting a stranger lock someone out."""
    scope = 'auth-login'
    rate = '10/min'

    def get_cache_key(self, request, view):
        data = request.data if isinstance(request.data, dict) else {}
        email = UserManager.normalize_email(str(data.get('email', '')))
        digest = EmailCode.make_digest(email, 'throttle', '')
        return f'throttle-{self.scope}-{self.get_ident(request)}-{digest}'


class CodesPerEmailHourly(SimpleRateThrottle):
    """Limits both the emails one person gets and the guesses at their codes."""
    scope = 'auth-code-hour'
    rate = '5/hour'

    def get_cache_key(self, request, view):
        digest = EmailCode.make_digest(view.email, 'throttle', '')
        return f'throttle-{self.scope}-{digest}'


class CodesPerEmailDaily(CodesPerEmailHourly):
    scope = 'auth-code-day'
    rate = '10/day'


# --- Input and output ---

class EmailField(serializers.EmailField):
    def to_internal_value(self, data):
        return UserManager.normalize_email(super().to_internal_value(data))


class NiserEmailField(EmailField):
    def to_internal_value(self, data):
        email = super().to_internal_value(data)
        if email.rpartition('@')[2] != settings.SIGNUP_EMAIL_DOMAIN:
            raise serializers.ValidationError(f'Use your @{settings.SIGNUP_EMAIL_DOMAIN} address.')
        return email


class PasswordField(serializers.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=128, trim_whitespace=False, **kwargs)


def check_password_strength(data):
    try:
        validate_password(data['password'], User(email=data['email'], name=data.get('name', '')))
    except DjangoValidationError as error:
        raise serializers.ValidationError({'password': error.messages})
    return data


class SignupSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    email = NiserEmailField(max_length=255)
    password = PasswordField()

    def validate(self, data):
        return check_password_strength(data)


class SignupConfirmSerializer(SignupSerializer):
    code = serializers.CharField(max_length=6)


class ResetSerializer(serializers.Serializer):
    email = EmailField(max_length=255)


class ResetConfirmSerializer(serializers.Serializer):
    email = EmailField(max_length=255)
    password = PasswordField()
    code = serializers.CharField(max_length=6)

    def validate(self, data):
        return check_password_strength(data)


class LoginSerializer(serializers.Serializer):
    email = EmailField(max_length=255)
    password = PasswordField()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'name', 'email']


# NISER's first batch joined in 2007.
FIRST_BATCH = 2007


class ProfileSerializer(serializers.Serializer):
    """Optional details, used to show what others in someone's batch find useful."""
    batch = serializers.IntegerField(allow_null=True, required=False)
    school = serializers.CharField(allow_blank=True, required=False)

    def validate_batch(self, year):
        if year is not None and not FIRST_BATCH <= year <= timezone.localdate().year:
            raise serializers.ValidationError('Choose the year you joined NISER.')
        return year

    def validate_school(self, abbr):
        if not abbr:
            return None
        school = School.objects.filter(abbr__iexact=abbr).first()
        if school is None:
            raise serializers.ValidationError('Choose a school.')
        return school


def describe_me(user):
    profile = user.profile
    return {
        **UserSerializer(user).data,
        # Batches are kept as the last two digits of the year.
        'batch': 2000 + profile.batch.name if profile.batch else None,
        'school': profile.school.abbr if profile.school else '',
    }


# --- Views ---

class MailFailed(APIException):
    status_code = 503
    default_detail = "We couldn't send the email. Please try again later."


WRONG_CODE = {'code': ['That code is wrong or has expired.']}


class AuthView(APIView):
    """Public, and ignores any token: an expired one must not block logging in."""
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [PerIP]

    def validated(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def limit_codes(self, email):
        # Called after validation, so that mistakes in the form don't count.
        self.email = email
        for throttle in (CodesPerEmailHourly(), CodesPerEmailDaily()):
            if not throttle.allow_request(self.request, self):
                raise Throttled(throttle.wait())

    def mail(self, email, subject, message):
        try:
            send_mail(subject, message, None, [email])
        except (SMTPException, OSError):
            logger.exception('Could not send an email')
            raise MailFailed

    def mail_code(self, email, purpose, subject, reason):
        code = EmailCode.issue(email, purpose)
        self.mail(email, f'{code} is your {subject}', (
            f'Your code is {code}\n\n'
            f'Enter it in the NISER App to {reason}. It works for 15 minutes.\n\n'
            "If you didn't ask for this, ignore this email and don't share the code.\n"
        ))

    def log_in(self, user):
        _, token = get_token_model().objects.create(user)
        return Response({'token': token, 'user': UserSerializer(user).data})


class Signup(AuthView):
    def post(self, request):
        email = self.validated(SignupSerializer)['email']
        self.limit_codes(email)
        if User.objects.filter(email=email).exists():
            self.mail(email, 'You already have a NISER App account', (
                'Someone, probably you, tried to sign up with this address, '
                'which already has an account.\n\n'
                'To get in, log in or use "Forgot password?" in the app.\n'
            ))
        else:
            self.mail_code(email, EmailCode.SIGNUP, 'NISER App sign-up code', 'finish signing up')
        return Response(status=204)


class SignupConfirm(AuthView):
    def post(self, request):
        data = self.validated(SignupConfirmSerializer)
        if not EmailCode.redeem(data['email'], EmailCode.SIGNUP, data.pop('code')):
            return Response(WRONG_CODE, status=400)
        try:
            with transaction.atomic():
                user = User.objects.create_user(**data)
        except IntegrityError:
            return Response(WRONG_CODE, status=400)
        return self.log_in(user)


class Reset(AuthView):
    def post(self, request):
        email = self.validated(ResetSerializer)['email']
        self.limit_codes(email)
        if User.objects.filter(email=email, is_active=True).exists():
            self.mail_code(email, EmailCode.RESET, 'NISER App password reset code', 'set a new password')
        return Response(status=204)


class ResetConfirm(AuthView):
    def post(self, request):
        data = self.validated(ResetConfirmSerializer)
        if not EmailCode.redeem(data['email'], EmailCode.RESET, data['code']):
            return Response(WRONG_CODE, status=400)
        user = User.objects.filter(email=data['email'], is_active=True).first()
        if user is None:
            return Response(WRONG_CODE, status=400)
        with transaction.atomic():
            user.set_password(data['password'])
            user.save(update_fields=['password'])
            # Log out everywhere, in case someone else had got in.
            user.auth_token_set.all().delete()
            return self.log_in(user)


class Login(AuthView):
    throttle_classes = [PerIP, PerLogin]

    def post(self, request):
        data = self.validated(LoginSerializer)
        user = authenticate(request, email=data['email'], password=data['password'])
        if user is None:
            return Response({'detail': 'Wrong email or password.'}, status=400)
        return self.log_in(user)


class Me(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(describe_me(request.user))

    def patch(self, request):
        serializer = ProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = request.user.profile
        data = serializer.validated_data
        if 'batch' in data:
            year = data['batch']
            profile.batch = None if year is None else (
                Batch.objects.filter(name=year % 100).first() or Batch.objects.create(name=year % 100)
            )
        if 'school' in data:
            profile.school = data['school']
        profile.save(update_fields=['batch', 'school'])
        return Response(describe_me(request.user))
