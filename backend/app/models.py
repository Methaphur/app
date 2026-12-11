import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

gender_choices = [
    ("M", "Male"),
    ("F", "Female"),
    ("O", "Others"),
    ("---", "---")
]

program_choices = [
    ("Int. M.Sc", "Int. M.Sc"),
    ("M.Sc", "M.Sc"),
    ("Ph.D", "Ph.D"),
    ("PostDoc", "PostDoc"),
    ("Others", "Others"),
    ("---", "---"),
]

class UserManager(BaseUserManager):
    @classmethod
    def normalize_email(cls, email):
        """Lowercase all of it, so that one person can't have two accounts."""
        return (email or '').strip().lower()

    def get_by_natural_key(self, email):
        return self.get(email=self.normalize_email(email))

    def create_user(self, email, password=None, **fields):
        if not email:
            raise ValueError('An email address is required.')
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **fields):
        fields.update(is_staff=True, is_superuser=True)
        return self.create_user(email, password, **fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, max_length=255)
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    objects = UserManager()

    def __str__(self):
        return f'{self.name} <{self.email}>'

    def save(self, *args, **kwargs):
        adding = self._state.adding
        self.email = UserManager.normalize_email(self.email)
        super().save(*args, **kwargs)
        # Posts belong to a Profile, so every user needs one.
        if adding:
            Profile.objects.get_or_create(user=self)


class EmailCode(models.Model):
    """A code emailed to someone to prove that the address is theirs."""

    SIGNUP = 'signup'
    RESET = 'reset'

    LIFETIME = timedelta(minutes=15)
    MAX_ATTEMPTS = 5

    email = models.EmailField(max_length=255)
    purpose = models.CharField(max_length=8, choices=[(SIGNUP, 'Sign up'), (RESET, 'Reset password')])
    digest = models.CharField(max_length=64)
    created = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['email', 'purpose'], name='one_code_per_email_and_purpose'),
        ]

    @staticmethod
    def make_digest(email, purpose, code):
        return salted_hmac('app.EmailCode', f'{purpose}:{email}:{code}', algorithm='sha256').hexdigest()

    @classmethod
    def issue(cls, email, purpose):
        """Create a code, replacing any earlier one."""
        code = f'{secrets.randbelow(1_000_000):06}'
        cls.objects.update_or_create(email=email, purpose=purpose, defaults={
            'digest': cls.make_digest(email, purpose, code),
            'created': timezone.now(),
            'attempts': 0,
        })
        return code

    @classmethod
    def redeem(cls, email, purpose, code):
        """Whether the code is right. Each code works once."""
        with transaction.atomic():
            row = cls.objects.select_for_update().filter(email=email, purpose=purpose).first()
            if (
                row is None
                or row.attempts >= cls.MAX_ATTEMPTS
                or row.created + cls.LIFETIME < timezone.now()
            ):
                return False
            if not constant_time_compare(row.digest, cls.make_digest(email, purpose, code)):
                row.attempts += 1
                row.save(update_fields=['attempts'])
                return False
            row.delete()
            return True


class School(models.Model):
    abbr = models.CharField(max_length = 5)  # abbreviation of the school
    name = models.CharField(max_length = 256)  # full name of the school
    appr = models.BooleanField(default=False)  # approval status of the school

    def __str__(self):
        return self.name + ' ('+ self.abbr.upper() + ')'

class Batch(models.Model):
    name = models.IntegerField()  # last two digits of the year of joining
    def __str__(self):
        return "B" + str(self.name)

class Course(models.Model):
    op = models.ForeignKey("Profile", on_delete=models.SET_NULL, null=True, blank=True)  # person who suggested the opening of the course
    code    = models.CharField('Code', max_length=6, unique=True)  # 4-6 digit course code
    # NISER renumbered its courses for the 2024 batch on (P303 became PHY303).
    # The old code still finds the course, as people and old links use it.
    old_code = models.CharField('Old code', max_length=6, blank=True, default='', db_index=True)
    name    = models.CharField('Name', max_length=128)  # name of the course (can contain spaces)
    school  = models.ForeignKey(School, on_delete=models.CASCADE)  # school in which the course is offered
    appr = models.BooleanField(default=False)  # approval status of the course

    def __str__(self):
        return (self.code.upper() + ' - ' + self.name)

    @staticmethod
    def find(courses, code):
        """The course with this code, or else the one that used to have it."""
        if not code:
            return None
        return courses.filter(code__iexact=code).first() or courses.filter(old_code__iexact=code).first()

class Profile(models.Model):

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    dp = models.ImageField(upload_to='profile_pictures', blank=True)
    vid = models.CharField(max_length=64, null=True)
    ip = models.GenericIPAddressField(null=True)
    joined = models.DateTimeField(default=timezone.now)
    data = models.TextField(max_length=2048, null=True, blank=True)
    school = models.ForeignKey(School, blank=True, null=True, on_delete=models.SET_NULL)
    batch = models.ForeignKey(Batch, blank=True, null=True, on_delete=models.SET_NULL)
    prog = models.CharField('Program', choices=program_choices, max_length=16, blank=True, default='')
    about = models.TextField('About', max_length=2048, blank=True, default='')
    karma = models.IntegerField(default=0)
    gender = models.CharField(max_length=16, choices=gender_choices, default="---")

    # Disabling it, re enable it when needed (in future, when we implement timetable generator)
    # courses = models.ManyToManyField("Course", blank=True)
    
    def __str__(self):
        return self.user.name


class Post(models.Model):
    """Something a student puts up for others to see, with a photo."""

    op = models.ForeignKey(Profile, on_delete=models.CASCADE, verbose_name='Owner')
    # Besides their email. Everyone can see these.
    phone = models.CharField(max_length=20, blank=True, default='')
    other_contact = models.CharField(max_length=200, blank=True, default='')
    hidden = models.BooleanField(default=False, help_text='Hides it from everyone but its owner.')
    created = models.DateTimeField(default=timezone.now)

    class Meta:
        abstract = True
        ordering = ['-created']


@receiver(post_delete)
def delete_photo(sender, instance, **kwargs):
    """Django keeps the files of things that are deleted."""
    if isinstance(instance, Post) and instance.photo:
        photo = instance.photo
        transaction.on_commit(lambda: photo.storage.delete(photo.name))


class Usage(models.Model):
    """
    How many phones and browsers opened the app, or one of its sections, in a day,
    week or month. Each counts itself once a period, so these are numbers of people,
    near enough. Who they are is never kept: not their account, address or device.
    """

    PERIODS = [('day', 'Day'), ('week', 'Week'), ('month', 'Month')]
    SECTIONS = [
        ('app', 'Any part of the app'),
        ('mess', 'Mess menu'),
        ('archive', 'Archive'),
        ('lnf', 'Lost & Found'),
        ('listings', 'Listings'),
        ('careers', 'Careers'),
        ('events', 'Events'),
        ('notifications', 'Notifications'),
        ('more', 'You'),
    ]
    PLATFORMS = [('web', 'Website'), ('android', 'Android app')]

    period = models.CharField(max_length=8, choices=PERIODS)
    start = models.DateField(help_text='The day, its Monday, or the 1st of the month.')
    section = models.CharField(max_length=16, choices=SECTIONS)
    platform = models.CharField(max_length=8, choices=PLATFORMS)
    version = models.CharField(max_length=16, blank=True, default='', help_text="The Android app's build.")
    count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'usage count'
        ordering = ['-start', 'period', 'section', 'platform', 'version']
        constraints = [models.UniqueConstraint(
            fields=['period', 'start', 'section', 'platform', 'version'], name='one_usage_row',
        )]

    def __str__(self):
        return f'{self.get_section_display()}, {self.period} of {self.start}'
