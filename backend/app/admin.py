from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import BaseUserCreationForm
from django.utils.html import format_html

from .models import Batch, Course, Profile, School, User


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
