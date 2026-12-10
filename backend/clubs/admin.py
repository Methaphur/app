from django.contrib import admin
from django.utils.html import format_html

from .models import Club, Event, Period, Venue


@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display = ('name', 'created', 'hidden')
    list_editable = ('hidden',)
    search_fields = ('name', 'about')
    autocomplete_fields = ('managers',)
    # Managers upload it in the app, which checks the photo.
    readonly_fields = ('logo', 'preview', 'created')

    @admin.display(description='')
    def preview(self, club):
        return format_html('<img src="{}" style="max-width: 160px">', club.logo.url) if club.logo else ''


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ('name', 'active')
    list_editable = ('active',)
    search_fields = ('name',)


@admin.register(Period)
class PeriodAdmin(admin.ModelAdmin):
    list_display = ('name', 'kind', 'first_day', 'last_day')
    list_filter = ('kind',)
    date_hierarchy = 'first_day'


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """For moderating events. Managers make them in the app, which checks the posters."""

    list_display = ('title', 'club', 'start', 'venue', 'cancelled', 'hidden')
    list_editable = ('hidden',)
    list_filter = ('hidden', 'cancelled', 'category', 'club')
    list_select_related = ('club', 'venue')
    search_fields = ('title', 'description', 'club__name')
    date_hierarchy = 'start'
    # Changing when it is has to tell people, which the app does.
    readonly_fields = ('club', 'start', 'end', 'series', 'poster', 'preview', 'created')

    def has_add_permission(self, request):
        return False

    @admin.display(description='')
    def preview(self, event):
        return format_html('<img src="{}" style="max-width: 320px">', event.poster.url) if event.poster else ''
