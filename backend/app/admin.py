from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import BaseUserCreationForm
from django.utils.html import format_html

from .models import Batch, Course, Profile, School, Usage, User


class UserCreationForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ('email', 'name')
        field_classes = {'email': forms.EmailField}


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = UserCreationForm
    ordering = ('email',)
    list_display = ('email', 'name', 'is_active', 'is_staff', 'date_joined')
    list_filter = ('is_active', 'is_staff')
    search_fields = ('email', 'name')
    readonly_fields = ('last_login', 'date_joined')
    fieldsets = (
        (None, {'fields': ('email', 'name', 'password')}),
        ('Permissions', {'fields': (
            'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions',
        )}),
        ('Dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {'fields': ('email', 'name', 'password1', 'password2')}),
    )


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'old_code', 'name', 'school', 'appr')
    list_editable = ('appr',)
    list_filter = ('appr', 'school')
    search_fields = ('code', 'old_code', 'name')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'school', 'batch', 'prog')
    list_select_related = ('user', 'school', 'batch')
    search_fields = ('user__email', 'user__name')


admin.site.register([School, Batch])


@admin.register(Usage)
class UsageAdmin(admin.ModelAdmin):
    """How many people used the app: only superusers may see it, and nobody may change it."""

    list_display = ('start', 'period', 'section', 'platform', 'version', 'count')
    list_filter = ('period', 'section', 'platform', 'version')
    date_hierarchy = 'start'

    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class PostAdmin(admin.ModelAdmin):
    """For moderating posts. They're made in the app, which checks the photos."""

    list_editable = ('hidden',)
    list_select_related = ('op__user',)
    raw_id_fields = ('op',)
    readonly_fields = ('photo', 'preview', 'created')
    date_hierarchy = 'created'

    def has_add_permission(self, request):
        return False

    @admin.display(description='')
    def preview(self, post):
        return format_html('<img src="{}" style="max-width: 320px">', post.photo.url) if post.photo else ''
